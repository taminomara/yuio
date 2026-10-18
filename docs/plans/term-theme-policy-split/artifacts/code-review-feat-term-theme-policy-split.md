# Code Review: feat/term-theme-policy-split

## 📋 Review Summary

| Task ID  | Category                              | File                                            | Fix                       | Description                                                                              |
| -------- | ------------------------------------- | ----------------------------------------------- | ------------------------- | ---------------------------------------------------------------------------------------- |
| CRIT-001 | Author review: Correctness            | yuio/io.py:618                                  | test-first (`/tdd`)       | The palette is never queried on Linux: `/dev/tty` never matches the stderr device        |
| WARN-001 | Testing: Coverage Gap                 | yuio/app.py:1269                                | test-first (`/tdd`)       | Nothing checks that `App.run` hands the scanned flags to `setup`                         |
| WARN-002 | Testing: Coverage Gap                 | yuio/io.py:619                                  | test-first (`/tdd`)       | The CI guard on the palette query is never exercised                                     |
| WARN-003 | Testing: Coverage Gap                 | yuio/io.py:745                                  | test-first (`/tdd`)       | `True` versus `ColorSupport.ANSI` as different settings is untested                      |
| WARN-004 | Clarity                               | yuio/io.py:685                                  | test-first (`/tdd`)       | A missing `sys.stdin` is stored as `None` in a non-optional field                        |
| WARN-005 | Docs Update: CHANGELOG.md             | CHANGELOG.md:213                                | by hand                   | The `ReprContext` default width flip is not in the release notes                         |
| WARN-006 | Concurrency                           | yuio/io.py:625                                  | by hand                   | Logging under the io lock inverts lock order against the logging handler                 |
| WARN-007 | Author review: Behavior               | yuio/io.py:736                                  | test-first (`/tdd`)       | A program that never calls `setup()` no longer gets its streams wrapped                  |
| WARN-008 | Author review: API Design             | yuio/io.py:902                                  | test-first (`/tdd`)       | `wrap_stdio` should be tri-state: keep, wrap, or unwrap                                  |
| WARN-009 | Author review: Code Maintainability   | yuio/io.py:3263                                 | restructure (`/refactor`) | Reaching the state does not guarantee it is fully configured (deferred by the author)    |
| SUGG-001 | Docs Update: CHANGELOG.md             | CHANGELOG.md:224                                | by hand                   | The `_repr_ctx_kwargs` note omits that `theme` moved out too                             |
| SUGG-002 | Documentation                         | yuio/term.py:536                                | by hand                   | Two docstrings use cross-references Sphinx cannot resolve                                |
| SUGG-003 | Error Handling                        | yuio/theme.py:767                               | test-first (`/tdd`)       | A `for_term` override returning `self` or `None` is not rejected                         |
| SUGG-004 | Testing: Coverage Gap                 | yuio/term.py:721                                | test-first (`/tdd`)       | The palette parser's success path is never exercised                                     |
| SUGG-005 | Testing: Edge Case                    | yuio/app.py:1269                                | test-first (`/tdd`)       | A raising `for_term` bypasses every `App.run` error handler                              |
| SUGG-006 | Testing: Edge Case                    | yuio/app.py:1631                                | test-first (`/tdd`)       | The flag prescan is blind to subcommand flag shadowing                                   |
| SUGG-007 | Structure                             | yuio/dbg.py:311                                 | restructure (`/refactor`) | The bug report reaches into private io state                                             |
| SUGG-008 | Structure                             | yuio/string.py:3612                             | restructure (`/refactor`) | The "narrow width but keep `None`" guard is repeated at nine sites                       |
| SUGG-009 | Structure                             | yuio/theme.py:757                               | restructure (`/refactor`) | The metaclass now has two near-identical wrapper closures                                |
| SUGG-010 | Structure                             | yuio/io.py:661                                  | restructure (`/refactor`) | Main and bypass channels are synced by hand                                              |
| SUGG-011 | Structure                             | yuio/io.py:3264                                 | restructure (`/refactor`) | Four channel accessors share one three-line body                                         |
| SUGG-012 | Behavior                              | yuio/app.py:1263                                | by hand                   | May never fire — the internal bug-report marker path skips the flag prescan              |
| SUGG-013 | Behavior                              | yuio/io.py:762                                  | test-first (`/tdd`)       | A failed reconfigure leaves `get_term()` and the channels on different terminals         |
| SUGG-014 | Behavior                              | yuio/theme.py:914                               | by hand                   | `for_term` re-entering `get_theme()` sees different themes on first push and reconfigure |
| SUGG-015 | Behavior                              | yuio/io.py:797                                  | by hand                   | A logged palette failure can build the display with the un-adapted theme                 |
| SUGG-016 | Clarity                               | yuio/term.py:724                                | by hand                   | The palette query docstring omits two guards its predecessor had                         |
| SUGG-017 | Standard: CLAUDE.md comment etiquette | conftest.py:35                                  | by hand                   | A root fixture comment promises more than the code delivers                              |
| SUGG-018 | Docs Update: io-output.md             | .agents/skills/yuio/references/io-output.md:232 | by hand                   | The `MessageChannel` signature block shows the old width default                         |
| SUGG-019 | Concurrency                           | yuio/term.py:721                                | by hand                   | The public palette query is unlocked and can race yuio's own                             |
| SUGG-020 | Concurrency                           | yuio/theme.py:761                               | by hand                   | Concurrent `for_term` calls on one theme corrupt override bookkeeping                    |
| SUGG-021 | Concurrency                           | yuio/io.py:661                                  | by hand                   | A cached channel can read a torn terminal/theme pair                                     |
| SUGG-022 | Concurrency                           | yuio/io.py:5185                                 | by hand                   | `stop()` restores streams before taking the lock                                         |
| SUGG-023 | Author review: Code Maintainability   | yuio/io.py:587                                  | restructure (`/refactor`) | Many small functions fragment the state logic and make it hard to read                   |
| SUGG-024 | Author review: Code Maintainability   | yuio/io.py:618                                  | by hand                   | The palette query opens `/dev/tty` instead of using the stderr terminal                  |
| SUGG-025 | Author review: Error Handling         | yuio/io.py:702                                  | by hand                   | A theme file that cannot be loaded is swallowed without a log line                       |
| SUGG-026 | Author review: Documentation          | yuio/io.py:795                                  | by hand                   | The re-entrancy comment in `_display()` does not explain itself                          |
| SUGG-027 | Author review: Structure              | yuio/io.py:810                                  | restructure (`/refactor`) | A plain channel should be its own bypass so `_bypass_twin` can go                        |
| SUGG-028 | Author review: Documentation          | yuio/io.py:894                                  | by hand                   | The split between `setup()` and `_configure()` is not explained                          |
| SUGG-029 | Author review: Performance            | yuio/io.py:1703                                 | by hand                   | `_prompt_state` takes the lock even when the answer is cached                            |
| SUGG-030 | Author review: Code Maintainability   | yuio/io.py:1723                                 | by hand                   | The split-device check depends on how `is_tty` is implemented                            |
| SUGG-031 | Author review: Structure              | yuio/io.py:1747                                 | restructure (`/refactor`) | `_PromptIo` duplicates a terminal the channel already carries                            |
| SUGG-032 | Author review: Code Style             | yuio/string.py:2756                             | by hand                   | The nested width conditional in `with_settings` should be flattened                      |
| SUGG-033 | Author review: Code Style             | yuio/term.py:659                                | by hand                   | Rename `_TermSupport` and `_resolve_term_support` to "capabilities"                      |
| SUGG-034 | Author review: Structure              | yuio/term.py:738                                | restructure (`/refactor`) | The palette guards are split across two modules; use `can_run_widgets` here              |

### Review Recommendation

This code should not be merged until the critical issues are resolved.

## Recommended Changes

### 🔴 Critical

**CRIT-001** **\[Author review]** `yuio/io.py:618` On Linux, no program built on this branch ever gets the terminal-adapted colours: `DefaultTheme.for_term` always receives `palette=None`, gradients and the background-aware low-priority colours fall back to their defaults, and `--bug-report` prints `has terminal palette: False` on a terminal that answers colour queries. This happens on every run whose stderr is a pseudo-terminal, which is the normal case, and it is the reason the author saw no adaptation in the tasks example. The author reproduced it in a shell and it was confirmed under a pty spawned with Python's `pty` module: `sys.stderr` is `/dev/pts/6` with inode `(28, 9)` and `st_rdev` 34822, while the handle `get_tty()` opens is `/dev/tty` with inode `(7, 11)` and `st_rdev` 1280, so `os.path.sameopenfile` in `_same_device` (`yuio/term.py:967-985`) returns `False` and the guard `yuio.term._same_device(term.ostream, tty.ostream)` in `_IoState._palette()` refuses the query. `/dev/tty` is an alias node with its own identity; no inode or device-number comparison can match it against the `/dev/pts/N` stream it stands for. On `main`, `_interrogate_terminal` queried the `/dev/tty` pair directly without comparing it to stderr, so the branch introduced the refusal. The suite did not catch it because every test builds both sides from one real file descriptor (`_MockedOStream(device=...)`), which `sameopenfile` matches. Fix (author's decision): never query through `/dev/tty`. Query through `state.stderr_term`, and only when stderr and stdin are one terminal and the process is in the foreground, which is what `query_terminal_palette` checks once SUGG-034 lands (`term.can_run_widgets` plus the two foreground checks). A redirected stdin is deliberately a refusal, not a case to route around: it means the program is likely in a pipeline where several processes share the controlling terminal, and a query from one of them garbles the others. So the gate in `_palette()` is the prompt state being `OK`: console attached, not CI, stdin and stderr one tty, and no flag overriding it. `--no-interactive` (`DISABLED`) suppresses the query on purpose, since a user passes it where derived interactiveness would be wrong and the terminal is not to be trusted. One wrinkle to decide: `--interactive` sets `FORCED` regardless of the streams, so keying on `OK` alone means no palette under that flag even on a plain terminal; if that matters, run the detection once more with `interactive=None` for the gate, so `FORCED` on a real terminal still queries and `FORCED` over a redirected stdin still does not. This drops the `get_tty()` call, the second colour resolution and the device comparison. A stderr redirected to another tty on its own gets no palette. Pin it with a test that runs a child under `pty.spawn` and asserts the query happened, and one that asserts a redirected stdin queries nothing. **Fix:** test-first (`/tdd`).

XXX fix together with warn-009

### 🟡 Warnings

**WARN-001** `yuio/app.py:1269` If a future edit dropped the `color=` and `interactive=` arguments from the `setup()` call in `App.run`, every test would still pass and `prog --no-color` would print in colour again. This happens whenever that wiring regresses, and nothing in the suite stands in the way today. The existing tests check only that the flags parse (`test/test_app.py:785-816` assert on the exit code) or that `_prescan` alone returns the right value. Add a test that runs `main.run(["--no-color"])` under `pytest.raises(SystemExit)` and reads `yuio.io.get_term().color_support`. Add another for `--no-interactive` that reads `yuio.io.interactive()`. **Fix:** test-first (`/tdd`).

XXX fix

**WARN-002** `yuio/io.py:619` On a CI runner that allocates a pseudo-terminal, Yuio would write colour queries to the terminal and wait for a reply that may never come. The `not detect_ci()` guard in `_palette()` prevents that, and no test exercises it. The autouse fixture in `test/conftest.py:322-329` clears every CI marker, so `detect_ci()` is `False` for the whole suite. Deleting the guard passes the tests. Reuse the `TestThemeAdaptation` fixture, set `GITHUB_ACTIONS=true`, reset `yuio.term._IN_CI`, touch `yuio.io.stderr`, and assert the query list stays empty. **Fix:** test-first (`/tdd`).

XXX fix

**WARN-003** `yuio/io.py:745` Simplifying `_same_setting` to `a == b` would pass the test suite, even though it would stop `setup()` from re-resolving the terminals correctly. No test mixes the two spellings that this would miss: `test_a_changed_color_re_adapts_and_re_queries` goes from `True` to `ANSI_256`, which differ numerically anyway. Calling `setup(color=True)` and then `setup(color=ColorSupport.ANSI)` must re-resolve the terminals, because `True` means "at least ANSI, raised by the environment" while the enum pins exactly ANSI. The two compare equal under `IntEnum`, so `_same_setting` checks the type as well. Add a test with `COLORTERM=truecolor` that goes `True` then `ANSI` and expects the level to drop to ANSI. **Fix:** test-first (`/tdd`).

XXX fix

**WARN-004** `yuio/io.py:685` A program run under `pythonw.exe` or a windowed frozen build has no standard input. With `--interactive`, a question now fails with `AttributeError: 'NoneType' object has no attribute 'readline'` instead of the end-of-input error the code is written to catch. This needs `sys.stdin` to be `None` and a forced prompt with no controlling terminal to move to, which is rare on Linux and ordinary on windowed Windows builds. On `main` the terminal constructor substituted a closed stream for a missing input (`if istream is None: istream = _ClosedIO()`). This branch deleted that branch and now feeds `sys.stdin` straight into `get_interactive_term_from_streams`. Its `istream` parameter and the `InteractiveTerm.istream` field (`yuio/term.py:366`) are both typed non-optional, so pyright cannot flag it. Restore the substitution in `_make_terms` with `yuio.util.ClosedIO()`, which `ReprContext.make_dummy` still uses for the same purpose, or widen the field to optional and document it. **Fix:** test-first (`/tdd`).

XXX fix

**WARN-005** **\[Docs Update: CHANGELOG.md]** `CHANGELOG.md:213` Anyone who builds a `yuio.string.ReprContext(term=..., theme=...)` by hand, the pattern the strings reference recommends for an I/O-free model layer, silently stops wrapping at 80 columns after upgrading. This is certain for every such caller. The constructor's no-`width` default moved from `theme.fallback_width` to unlimited (`yuio/string.py:2302`). The release note lists ten surfaces where "leaving the argument out inherits as before". It never says this public constructor's default changed. The team's ledger already notes no test pins the new default. Add `ReprContext(...)` to that entry and a migration-table row. **Fix:** by hand.

XXX fix

**WARN-006** `yuio/io.py:625` Two threads can freeze the whole process, needing an external kill. It takes three things at once: a `yuio.io.Handler` attached to Yuio's internal logger, a colour query to the terminal that raises, and another thread logging at that moment. The handler is what `YUIO_DEBUG`, an interactive Python session, and an app in dev mode all attach through `enable_internal_logging(add_handler=True)`. That combination is uncommon, but it is exactly the setup someone debugging a flaky terminal has running. The stdlib runs `emit` inside `with self.lock`. `Handler.emit` then takes `_IO_LOCK` through `_stderr_channel()`, so the logging path orders `Handler.lock` before `_IO_LOCK`. `_palette()` holds `_IO_LOCK` for its whole body and calls `yuio._logger.warning(...)` from inside it, which orders the two locks the other way. The function it replaced, `yuio.term._prepare_terminal_theme`, logged after releasing its lock with a comment naming this exact hazard. Move the warning outside the `with _IO_LOCK:` block, as the old code did. **Fix:** by hand.

XXX defer, this is already planned for later

**WARN-007** **\[Author review]** `yuio/io.py:736` A program that uses `yuio.io` but never calls `setup()` now keeps its raw `sys.stdout` and `sys.stderr`, so a plain `print()` during a task lands on top of the progress bar. This happens for every such program on every run; the author considers the automatic wrapping necessary. The marker asks why `_state()` builds with `_build_state` rather than `_configure`, and whether theme adaptation and stream wrapping were lost on purpose. The two halves differ. Theme adaptation is not lost by the lazy build: `_stderr_channel()`, `_stdout_channel()` and their bypass twins run the push on first use, and `get_theme()` goes through them. The adaptation the author did not see is missing for another reason, CRIT-001: the push runs, but the palette query inside it is refused on every Linux terminal. Stream wrapping was removed on purpose by the design (decision D-40) and the release notes now say only `setup()` and `wrap_streams()` wrap; the author's marker reverses that decision. Restoring it means wrapping in `_display()` when the display is first built, with the exit-time restore that `_ensure_bg_updates` registers, and reverting the three release-note passages and the migration prose that describe wrap-on-setup-only. **Fix:** test-first (`/tdd`).

XXX fix

**WARN-008** **\[Author review]** `yuio/io.py:902` A second `setup()` call cannot undo wrapping today: `wrap_stdio=False` leaves the streams in whatever state an earlier call left them, so a program that wrapped once has to call `restore_streams()` by hand. The author wants `wrap_stdio` tri-state: `MISSING` keeps the current state, `True` wraps, `False` unwraps. This changes the public `setup()` signature and the `wrap_stdio` parameter docs (`yuio/io.py:866-882`), and the changelog entry on `setup(wrap_stdio=False)` at `CHANGELOG.md:166-176`. **Fix:** test-first (`/tdd`).

XXX fix

**WARN-009** **\[Author review]** `yuio/io.py:3263` Any new caller that reaches `_state()` and forgets to call `_adapt_themes()` gets channels whose theme is still the base theme, and nothing tells them. Today six sites remember the call (`_stderr_channel`, `_stdout_channel`, the two bypass accessors, `_display` and `_configure`); `get_term()` and yuio.dbg.\_terminal() reach the state without it. The author's direction: reaching the state should guarantee it is fully configured, so the push belongs inside `_state()` (or a single accessor that everything else uses), and the scattered `_adapt_themes()` calls go. One constraint shaped the current shape and has to survive the move: a `for_term` override may call `get_theme()`, which must return the base theme during the first push rather than re-entering it (`_adapt_themes` sets `_themes_adapted` first for that reason, and `test_a_for_term_that_asks_for_the_theme_gets_the_base` pins it). SUGG-011 dissolves if this lands. Deferred by the author: of the ten sites that reach the state, six only read facts (`get_term`, `_prompt_state`, a user channel's `theme` fallback, the bug report, and the four stream helpers), and a state that is fully configured on every access would run the palette query and, through the display, the refresh thread for them too. The author has further work planned on the state accessors, so this stays open until then.

Agreed direction for that work, settled in review. The six "may Yuio treat this terminal as its own" checks (`_detect_prompt_state`, the palette gate in `_palette()` plus the guards in `query_terminal_palette`, `_make_channel`, `_should_draw_interactive_tasks`, `_wait_for_foreground`, and the widget choice in `_ask`) mix three kinds of question: device facts, which `InteractiveTerm` already answers (`is_tty`, `can_run_widgets`, with Windows VT folded into `color_support`); process policy, which is scattered; and the moment (foreground), which must stay per call. The policy becomes one frozen record on the state, computed once per configuration and dropped when `interactive` or `color` changes:

```python
@dataclass(frozen=True, slots=True)
class _TerminalPolicy:
    interactive: bool          # the flag when given, else owns_terminal
    owns_terminal: bool        # problem is None
    problem: str | None        # first failing check, for the skip notice
    may_query_palette: bool    # interactive and owns_terminal and stderr_term.can_run_widgets

def _resolve_terminal_policy(state) -> _TerminalPolicy:
    term = state.stderr_term
    if not _console_is_attached():
        problem = "no console is attached"
    elif state.in_ci:
        problem = "a continuous integration environment was detected"
    elif not term.istream_is_tty:
        problem = "the input stream is not a terminal"
    elif not term.ostream_is_tty:
        problem = "the output stream is not a terminal"
    elif not term.is_same_device:
        problem = "the input and the output streams are different devices"
    else:
        problem = None
    owns = problem is None
    interactive = owns if state.interactive is None else state.interactive
    return _TerminalPolicy(
        interactive, owns, problem,
        interactive and owns and term.can_run_widgets,
    )
```

Consequences: `_PromptState`, `_prompt_state`, `_detect_prompt_state` and the enum-to-text mapping in `_skip_reason` go, and `_skip_reason` reads `problem` (or "interactive mode is turned off" when the flag is `False`); `interactive()` reads `policy.interactive`; `_palette()` queries `state.stderr_term` when `policy.may_query_palette` holds (the CRIT-001 fix), so `--no-interactive` and a redirected stdin both suppress the query while `--interactive` still asks; `query_terminal_palette` keeps only `term.can_run_widgets` plus the two foreground checks (SUGG-034); `_make_channel` and the static half of `_should_draw_interactive_tasks` share one "draws tasks on this term" predicate, with only `_is_foreground` left per render; `_wait_for_foreground` tests `io.term.is_tty`. The check order above is behaviour: `TestWhichConditionTheReportNames` pins that the skip notice names the first condition that holds, in this order. SUGG-030 closes with this change. **Fix:** restructure (`/refactor`).

XXX fix

### 🔵 Suggestions

**SUGG-001** **\[Docs Update: CHANGELOG.md]** `CHANGELOG.md:224` (enclosing entry: the `_repr_ctx_kwargs` note under `## [Unreleased]`, confirmed by reading lines 222-227 in isolation) A subclass author who reads that the dictionary "no longer holds `ignore_suspended` or `term`" will still expect `theme` there and get a `KeyError`. This branch also moved `theme` into `MessageChannelBase._theme` (`yuio/io.py:2646`), so the note is one item short. Add `theme` to the list. **Fix:** by hand.

XXX fix

**SUGG-002** `yuio/term.py:536` (enclosing member: `get_tty`, confirmed by reading lines 521-560 in isolation; second site `yuio/term.py:613-614` in `get_term_from_stream`, lines 594-628) The rendered documentation shows unlinked text where a link to `ColorSupport` belongs, and `poe doc` now prints three warnings that `main` did not. The two new docstrings write `` :class:`ColorSupport` `` and `` :attr:`~ColorSupport.ANSI` `` without a module path; every other reference in the package uses `yuio.color.ColorSupport`. The `get_tty` parameter text lists the variables it reads as `NO_COLOR`, `FORCE_COLOR`, `TERM` and `COLORTERM`. The resolver it calls also reads `FORCE_NO_COLOR` and `YUIO_FORCE_FULL_TERM_SUPPORT`. Qualify the references and complete the list. **Fix:** by hand.

XXX fix

**SUGG-003** `yuio/theme.py:767` (enclosing member: `_ThemeMeta.__new__`, the `_wrapped_for_term` closure, confirmed by reading lines 741-772 in isolation) A theme author who ports an old `__init__`-style theme and writes `return self` gets no error. Their colours never reach the channels, though, and a later `set_color` through `get_theme()` mutates the base theme, which the release notes say cannot happen. One who forgets the `return` sees `AttributeError: 'NoneType' object has no attribute '_Theme__expected_source'`, a mangled name with no hint at the mistake. Both are development-time slips, so they surface early, but neither points at the cause. The wrapper assigns `result._Theme__expected_source` without checking `result`. Raise a `TypeError` naming the contract when the result is not a `Theme` or is the receiver. **Fix:** test-first (`/tdd`).

XXX fix

**SUGG-004** `yuio/term.py:721` A terminal that answers the colour queries could have its red and blue swapped in the adapted theme and no test would notice. Every caller of `_query_standard_colors` in the suite replaces it with a stub, so the parse of a real reply into a `TerminalPalette` never runs. The parser predates this branch, which is why this stays low. But `query_terminal_palette` is now public and documented, so its main path deserves one test. `test/test_term.py` already has `mock_term_io(should_query_osc=True, ...)` with a canned reply that nothing uses. Assert on the returned palette's fields, not on intermediate state. **Fix:** test-first (`/tdd`).

XXX fix

> **Deferred tests:** The following test cases were considered but excluded because brittleness risk outweighs value: `RenderContext.make_repr_context(width=None)` explicitly disabling wrapping (`yuio/widget.py:1080`; no internal caller passes `None`, and reverting the sentinel check would break every default-path widget test anyway), and `_ShortUsageFormatter`'s `width=None` guard (`yuio/cli.py:3758-3765`; removing it fails loudly with a `TypeError` rather than silently, and the common `_CliFormatter` path is already covered by `TestHelpWidthOffATerminal`).

**SUGG-005** `yuio/app.py:1269` A third-party theme with a bug in `for_term` turns every invocation of the app, including `--help`, into a raw Python traceback with an uncontrolled exit code. This fires whenever such a theme is installed, on every run. On `main` a raising theme constructor already crashed the same way, because `setup()` sat outside `App.run`'s `try:` there too. This is a widening rather than a new hole: `for_term` is a new, documented extension point that `setup()` now runs synchronously. `test/test_app.py` has no theme test at all. Either move the `_prescan`/`setup()` pair inside the `try:`, so a broken theme prints `Error: ...` and exits with code 3. Or say in the `App.theme` docs that a raising override crashes before any error handling applies. **Fix:** test-first (`/tdd`).

XXX defer for now

**SUGG-006** `yuio/app.py:1631` An app whose subcommand declares its own `color` option, say `myapp paint --color=true`, has that value read as the global colour setting as well. Output colour flips for a flag that documents itself as subcommand-local. The parser only warns about the shadowing (`yuio/cli.py:2614-2621`), so nothing tells the author. Validator counter-point: `main` scanned the raw argument list the same way in `yuio.term._detect_explicit_color_settings`, so this is a relocated pre-existing weakness, not a regression of this branch. Stop the scan at the first positional token, or say in the shadowing warning that the prescan reads the flag globally. **Fix:** test-first (`/tdd`).

XXX don't fix

**SUGG-007** `yuio/dbg.py:311` A later rename inside `yuio.io`'s private state would break the `--bug-report` dump with no public contract to warn the author. The terminal section now calls the private `yuio.io._state()` and reads `_IoState` fields and the private `_palette()` method. Before, it used the public `yuio.io.stderr.term`. The same diff moved the TTY section the other way, from private `yuio.term` globals to public functions, so the picture is mixed. Consider a small public or semi-public accessor on `yuio.io` that returns the facts the dump needs. **Fix:** restructure (`/refactor`).

XXX don't fix

**SUGG-008** `yuio/string.py:3612` The next contributor who subtracts an indent from a width will either hit `TypeError: unsupported operand type(s) for -: 'NoneType' and 'int'` or wrap at 80 where the caller expected no wrapping. The guard "narrow the width but keep `None` as `None`" is re-derived independently at nine sites, each in a different form. Those sites are `Indent`, `Md`, `Rst`, `Wrap` and `Hr` in `yuio/string.py` (3612, 3661, 3725, 3918, 4069), two sites in `yuio/cli.py` (3334, 3762), `_LogTaskChannel.make_repr_context` (`yuio/io.py:4355`), and `_CodeRenderer` (`yuio/parse.py:6136`). The four `_StrBase` subclasses also copy the same `ctx.width if self._width is MISSING else self._width` line. A small helper, or a `_StrBase._resolve_width(ctx)` method, would give the rule one home. **Fix:** restructure (`/refactor`).

XXX don't fix

**SUGG-009** `yuio/theme.py:757` A fix applied to one metaclass wrapper and not the other is easy to miss in this already subtle code. `_ThemeMeta.__new__` now carries two near-identical closures that save, set and restore `__expected_source` around a call: one for `__init__` (lines 741-753) and one for `for_term` (755-770). They differ only in that the second also stamps the returned copy. One helper with a flag for that difference would make the "keep in sync" fact explicit. **Fix:** restructure (`/refactor`).

XXX don't fix

**SUGG-010** `yuio/io.py:661` A future field that varies per destination has to be pushed onto two objects, and forgetting the second silently desynchronises `SuspendOutput().stderr` from `yuio.io.stderr`. The bypass channels are separate `_DisplayChannel` instances built by `_bypass_twin` (815-819), and `_adapt_themes` assigns `term` and `_theme` onto both members of each pair by hand. Today only this one place writes them, so nothing drifts yet. Let the bypass twin read `term` and `theme` from its pair and differ only in the suspension flag. **Fix:** restructure (`/refactor`).

XXX don't fix

**SUGG-011** `yuio/io.py:3264` Four private accessors (`_stderr_channel`, `_stdout_channel`, `_bypass_stderr_channel`, `_bypass_stdout_channel`) share the same three-line body: build the state, run the theme push, return one field. Two existed before; two were copied in. This is cosmetic and private to the module. One parameterised helper would do. **Fix:** restructure (`/refactor`).

XXX don't fix

**SUGG-012** `yuio/app.py:1263` May never fire — a bug-report dump produced through the internal `--yuio-bug-report--` marker would show `color setting: None` and `interactive: None` whatever the user passed. `--no-color` would not strip colour from it. The marker check runs before `_prescan` and `setup()`, so those flags are never applied on that path. The same holds for `--yuio-custom-completer--`, which prints no colour. The marker has no caller anywhere in the repository, so today this is dead code. The public `--bug-report` option instead runs `print_report` from inside argument parsing, after `setup`, at `yuio/cli.py:2025-2034`. Either delete the marker path or move the prescan above both early exits. **Fix:** by hand.

XXX don't fix, intentional

**SUGG-013** `yuio/io.py:762` After a `setup(color=...)` call whose theme raised from `for_term`, `yuio.io.get_term()` reports the new terminal. `yuio.io.stderr` still prints with the old one until the next successful push. This needs a user theme that raises during a reconfigure and a program that catches the error and carries on, which is unusual. `_configure` rebinds `state.stderr_term` and `state.stdout_term` before `_adapt_themes()` runs, and `_adapt_themes` updates the channels only after `for_term` succeeds, with no rollback. Rebind the terms only after the push succeeds, or roll them back on failure. **Fix:** test-first (`/tdd`).

XXX fix

**SUGG-014** `yuio/theme.py:914` A theme author who calls `yuio.io.get_theme()` from inside `for_term` gets the un-adapted base theme on the first push, and the previously adapted theme on a later reconfigure. Neither case gives a warning. This only matters for that unusual pattern. The behaviour is deliberate: the push sets `_themes_adapted` before calling `for_term`, and channel themes are overwritten only on success. But the `for_term` docstring does not mention it. Add one sentence there. **Fix:** by hand.

XXX don't fix

**SUGG-015** `yuio/io.py:797` The one warning that reports a failed colour query can itself render with the wrong theme. When the query raises, `_palette()` logs from inside `_adapt_themes`. With a `yuio.io.Handler` installed and stderr on the task terminal, `Handler.emit` re-enters `_display()`, which builds the `_Display` while `stderr_channel.theme` still falls back to the base theme. The outer push then calls `reconfigure`, so the state converges immediately. Moving the log call outside the lock (WARN-006) also removes this window. **Fix:** by hand.

XXX don't fix

**SUGG-016** `yuio/term.py:724` A caller who follows the docstring's "Returns `None` when..." list will call `query_terminal_palette` on a `TERM=dumb` terminal or inside a CI job with a pseudo-terminal. The function will then write seventeen escape queries and block for the read timeout. The list reads as exhaustive but omits the two refusals its private predecessor had: `color_support < ANSI` and `detect_ci()`. Those two now live only in `yuio/io.py:617-620`. Either name those two conditions as the caller's responsibility, or restore the colour check in the function. **Fix:** by hand.

XXX fix along with other concerns about query guards

**SUGG-017** **\[Standard: CLAUDE.md comment etiquette]** `conftest.py:35` A developer with `YUIO_FORCE_FULL_TERM_SUPPORT` exported, the variable this project's own `poe doc` workflow sets, gets coloured output from the Sybil examples and a run of confusing failures. The comment beside `color=False` says plain output is guaranteed "whatever the developer's shell exports". The resolver checks that variable first (`yuio/term.py:670-672`), before it looks at `color_support`. `test/conftest.py:422-432` deletes all six colour variables. The root fixture deletes none. Delete them here too, or narrow the comment. **Fix:** by hand.

XXX don't fix

**SUGG-018** **\[Docs Update: io-output.md]** `.agents/skills/yuio/references/io-output.md:232` An agent that copies this signature block will conclude `MessageChannel(term, width=None)` is a no-op and silently turn wrapping off on a terminal channel. The block shows `width: int | None = None`, but the code is `width: int | None | yuio.Missing = yuio.MISSING` (`yuio/io.py:3176`). The same file's prose, six paragraphs later, says `width=None` disables wrapping. The `theme=` and `from_stream` parts of this block were updated in this diff. Update the `width` line and add a clause saying `MISSING` measures the destination. **Fix:** by hand.

XXX fix

**SUGG-019** `yuio/term.py:721` A program that follows the documented pattern of querying a second terminal itself can garble both replies or bake a wrong colour into the process-wide theme. It can also leave the keyboard locked until the user resets the terminal. This needs a user call on the same physical tty as Yuio's own query, at the same moment, from another thread. That is the recommended custom-destination pattern in the plan, but an unusual timing. The old private path serialised every query under `yuio.term._LOCK` and memoised the answer. The public function takes no lock. Take `_LOCK` around the raw-mode exchange. **Fix:** by hand.

XXX don't fix

**SUGG-020** `yuio/theme.py:761` Two threads calling `for_term` on the same theme instance at once, one being Yuio's own push and the other a user's direct call, can attribute an override to the wrong class. That means a subclass colour can be clobbered by a base default, or the reverse. The same race can also raise a spurious `TypeError` from correct theme code. This needs that concurrent pair, which is uncommon. The wrapper saves and restores `__expected_source` on the instance itself, with no lock and no thread-local storage. The same wrapper was safe on `__init__`, because construction runs once. Store the expected source in a thread-local or a context variable. **Fix:** by hand.

XXX don't fix

**SUGG-021** `yuio/io.py:661` Code that caches `yuio.io.stderr` once and reads it later can format one message for the old terminal's colours but the new terminal's width, or the reverse. This happens if a `setup(color=...)` on another thread lands between the two reads. The glitch is limited to messages formatted in that window. `_adapt_themes` assigns `channel.term` and then `channel._theme` as separate writes, and the readers take no lock. The `setup()` docstring already warns about the theme half. The terminal half is new, because `term` did not change after construction before this branch. Assign the pair through one object, or extend the docstring. **Fix:** by hand.

XXX don't fix

**SUGG-022** `yuio/io.py:5185` A `wrap_streams()` call racing process shutdown can leave `sys.stdout` and `sys.stderr` wrapped around a display whose refresh thread has already exited. Writes still go through, so this is cosmetic. Reaching it needs an exit handler registered after Yuio's own that re-enables wrapping. `stop()` calls `restore_streams()` before it takes `_IO_LOCK`, and does not re-check `streams_wrapped` once it has the lock. Move the restore inside the locked section. **Fix:** by hand.

XXX don't fix

**SUGG-023** **\[Author review]** `yuio/io.py:587` A reader following one request through the state has to hop between `_state`, `_build_state`, `_make_terms`, `_load_theme`, `_make_channel`, `_bypass_twin`, `_configure`, `_display` and the four channel accessors, and loses the thread. The author's marker: lots of small functions fragment the logic and make the code hard to read. Fold the one-caller helpers back into their callers where the name adds nothing, and keep a helper only where two callers share it. WARN-009 and SUGG-027 remove several of these on their own. **Fix:** restructure (`/refactor`).

XXX fix

**SUGG-024** **\[Author review]** `yuio/io.py:618` Asking for the palette opens `/dev/tty` even though the state already holds a terminal that pairs stderr with stdin. The marker asks why `get_tty()` is used instead of `term`. The answer from the code: it buys nothing today. `query_terminal_palette` refuses whenever the process's own `sys.stdin` is not a terminal, so the only case where the `/dev/tty` pair differs from `state.stderr_term` (stdin redirected, stderr on the terminal) is refused anyway. Using `state.stderr_term` directly drops the tty open, the `_same_device` comparison and the second colour resolution, and keeps "building the state never opens the controlling terminal" true for the first push as well. Since the review, that comparison turned out to be the cause of CRIT-001, so this change is the fix for it rather than a cleanup. If SUGG-034 lands, `term.can_run_widgets` is then the whole guard. **Fix:** by hand.

XXX fix

**SUGG-025** **\[Author review]** `yuio/io.py:702` A theme file named by `YUIO_THEME_PATH` that cannot be read (wrong permissions, a directory, a decoding error) is replaced by the default theme with no trace, so a user wonders why their colours are gone. The marker asks whether to log something. Two things to weigh before doing so: `test_a_configured_theme_file_that_cannot_be_read_falls_back_silently` in `test/test_io.py` pins the current silence, and `_load_theme` runs inside `_build_state` under `_IO_LOCK`, so a log call here would recreate the lock-order inversion in WARN-006 unless it is issued after the lock is released. A `ThemeWarning` (which `yuio.theme.load()` already uses for a malformed file) may fit better than a log record. **Fix:** by hand.

XXX defer

**SUGG-026** **\[Author review]** `yuio/io.py:795` The comment "The push can build a display re-entrantly through a log handler, so the absence check comes after it" leaves the reader without the mechanism. What it means: `_adapt_themes()` can run user code and log (a `for_term` override, or the palette query failing), and with a `yuio.io.Handler` attached that log record prints through `_stderr_channel()._print`, which calls `_display()` again from inside the push. If the outer `_display()` had tested `state.display is None` before the push, it would then build a second display and overwrite the inner one. Reword the comment to say that a record logged during the push may build the display first. **Fix:** by hand.

XXX fix

**SUGG-027** **\[Author review]** `yuio/io.py:810` `_make_channel` returns a plain `MessageChannel` for a destination the display never pauses, and `_bypass_twin` then has to `isinstance` its result to decide whether a second object is needed. The author's direction: make `_make_channel` return a channel that is its own bypass, so the twin builder and the type check go away. One way: give `_DisplayChannel` the bypass flag as a per-instance value and let the plain case be a `_DisplayChannel` whose display never holds it, or return the `(channel, bypass)` pair from one place. This is the author's preferred shape for the sync problem in SUGG-010. **Fix:** restructure (`/refactor`).

XXX fix

**SUGG-028** **\[Author review]** `yuio/io.py:894` The marker asks why `setup()` and `_configure()` are two functions. From the code: `_configure` is the state write (build or re-apply settings, then push), runs entirely under `_IO_LOCK`, returns the state, and is what the tests call directly; `setup` adds the three side effects the design keeps out of the state, building the display, starting background updates (which installs the `SIGCONT` handler and so should run on the main thread), and wrapping streams. So yes, the split keeps the display and the refresh thread lazy for programs that never call `setup()`. Nothing in the code says this. Either a two-line comment above `_configure`, or fold it into `setup` if WARN-007 makes the display eager anyway. **Fix:** by hand.

XXX fix

**SUGG-029** **\[Author review]** `yuio/io.py:1703` Every `interactive()` call, and so every question, takes `_IO_LOCK` even after the answer is cached. This is a small cost on a hot-ish path, and it contends with a background refresh that also holds the lock. Read `state._prompt_state` first and take the lock only when it is `None`, the double-checked pattern `_state()` itself uses. **Fix:** by hand.

XXX fix

**SUGG-030** **\[Author review]** `yuio/io.py:1723` `_detect_prompt_state` reports `SPLIT_DEVICE` when `not term.is_tty`, which is only right because the two earlier checks already ruled out the other two inputs to `is_tty`. A later change to `is_tty` would silently change which reason a skipped question names. Test `term.is_same_device` directly. **Fix:** by hand.

XXX fix

**SUGG-031** **\[Author review]** `yuio/io.py:1747` `_PromptIo` carries a `term` next to a `channel` that already has one, and the marker asks why. From the code, `io.term` is always `io.channel.term`: in the forced case the channel is `_DisplayChannel(tty, ...)` and the term is that same `tty`; in the fallback case the channel is the bypass stderr channel, whose term the push set to `state.stderr_term`. The only thing the extra field buys is a static type: `MessageChannelBase.term` is a `Term`, and the prompt code needs `InteractiveTerm` for `istream`. Drop the dataclass and pass the channel, with a narrow typed accessor or a cast at the two places that read `istream`. **Fix:** restructure (`/refactor`).

XXX fix

**SUGG-032** **\[Author review]** `yuio/string.py:2756` The three-way conditional expression inside `with_settings` that maps `MISSING`, `None` and an integer to the new width is hard to read inline. Resolve the value on its own lines before the tuple assignment, with the `None` case as a separate statement. **Fix:** by hand.

XXX fix

**SUGG-033** **\[Author review]** `yuio/term.py:659` "Support" reads as a boolean ("is it supported?") while the tuple carries a colour level and a unicode flag. Rename `_TermSupport` to `_TermCapabilities` and `_resolve_term_support` to `_resolve_term_capabilities`; the two callers are `get_tty` and `yuio.io._make_terms`, plus `test/conftest.py` and `test/test_term.py`. **Fix:** by hand.

XXX fix

**SUGG-034** **\[Author review]** `yuio/term.py:738` A program that opens a second terminal itself and asks it for a palette is refused because the process's own `sys.stdin` is not a terminal, which has nothing to do with the terminal it asked about. That is the `_stream_is_tty(__stdin)` guard at line 743; it is process policy and belongs in `_IoState._palette`. The Windows check at line 738 refuses when VT processing is off, which is a colour-support fact `_resolve_term_support` already folded into `color_support`, so a colour-level check covers it. The author's overall point: today some guards live here and some in `_IoState._palette`, and the split has no rationale. Direction: `query_terminal_palette` checks `term.can_run_widgets` (one terminal, colour at least ANSI) plus the two foreground checks, and `_palette` owns the CI and stdin policy. This reverses the plan's "device guards only" decision (D-3) and makes SUGG-016's docstring gap moot. **Fix:** restructure (`/refactor`).

XXX fix

### 🟡 YAGNI

> These findings will not be corrected unless explicitly requested. They are documented so the team can decide consciously whether to keep, simplify, or defer the items.

**YAGNI-001** **\[Simpler-version available]** `yuio/term.py:660` — `_TermSupport.is_unicode` threads a second return value through `_resolve_term_support` that is non-`None` in exactly one branch (`YUIO_FORCE_FULL_TERM_SUPPORT`). Every caller unpacks that field, which is `None` otherwise. (a) Failing evidence: no code path breaks without the extra tuple field. The evidence backs the env-var behaviour, not the two-field return. (b) Anti-pattern: symmetry, a second value riding along for one branch. (c) Simpler form: check the variable inside `get_term_from_stream`'s unicode computation and return a plain `ColorSupport`. Reopen / keep when: a second caller needs a unicode override that is not the docs-recording switch.

XXX don't fix

**YAGNI-002** **\[Defensive guard at a trusted boundary]** `yuio/term.py:698` — `_as_color_support` raises a hand-written `TypeError` for a value its annotation (`ColorSupport | bool`) already forbids in a repository checked with pyright strict. (a) Failing evidence: no incident or code path needs it. The only rejection test covers `None`, which the annotation also forbids. (b) Anti-pattern: defensive guard where the type checker owns the boundary. (c) Simpler form: keep the two `bool` branches, which are load-bearing because `ColorSupport` is an `IntEnum`, and end with `ColorSupport(color_support)`. Reopen / keep when: an untyped caller outside the checked tree starts passing arbitrary objects.

XXX fix

## ✅ What's Good

- The branch fixes a real hang in the text wrapper. With a continuation indent wider than the width, `_append_word_with_breaks` looped forever on `main`. The new `while word and ...` guard terminates it, and the tests pin negative, zero and one-column widths with a line budget.
- The module invariants the design promised hold on inspection. `sys.argv` is read only in `yuio/app.py`, `yuio/io.py` keeps exactly the three intended module-level names, `_resolve_term_support` has exactly its two intended callers, `yuio/term.py` never touches `sys.stdout` or `sys.stderr`, and the import graph `term ← theme ← io ← app` has no cycle.
- Security surface narrowed rather than widened: colour queries now require that input and output be one device, and the `MessageChannelBase` constructor rejects a raw stream with a clear `TypeError`. No dependency changed. The secret-input paths (`describe_value`, `_replace_error`, `_getpass`) were traced and still hide the typed value.
