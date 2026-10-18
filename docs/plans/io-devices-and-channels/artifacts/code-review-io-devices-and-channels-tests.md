# Code Review: tests added by "IO devices and channels" (f183b9b)

## 📋 Review Summary

| Task ID  | Category | File | Fix | Description |
| -------- | -------- | ---- | --- | ----------- |
| WARN-001 | Structure | `conftest.py:44` | restructure (`/refactor`) | Root conftest hand-rolls the global reset and misses two globals the suite now asserts on |
| WARN-002 | Clarity | `test/test_app.py:585` | by hand | The "flags are pinned" tests compare against a literal in the same file, not the scan they claim to pin |
| WARN-003 | Structure | `test/test_io.py:388` | restructure (`/refactor`) | The cold-output-layer fixture is copied verbatim into six classes |
| WARN-004 | Clarity | `test/test_io.py:2136` | by hand | A `width` override and its comment do nothing in two report classes |
| WARN-005 | Structure | `test/test_io.py:2565` | restructure (`/refactor`) | Six competing ways to install io state; the fixture that fits sits unused above its natural caller |
| WARN-006 | Structure | `test/test_io.py:3849` | restructure (`/refactor`) | The same `term`, `width` and `prompt_state` overrides are re-declared in six to eight classes each |
| SUGG-001 | Docs Update: decision-log.md | `docs/plans/io-devices-and-channels/artifacts/decision-log.md:116` | by hand | Decision D8 describes heading spacing the commit removed |
| SUGG-002 | Structure | `test/test_app.py:589` | restructure (`/refactor`) | `TestColorFlag` and `TestInteractiveFlag` are the same six tests twice |
| SUGG-003 | Clarity | `test/test_io.py:1021` | by hand | The source-order test over-matches local assignments and lives in the wrong file |
| SUGG-004 | Structure | `test/test_io.py:1722` | restructure (`/refactor`) | The four-stream "nothing else was written" block recurs about twenty times |
| SUGG-005 | Clarity | `test/test_io.py:1879` | restructure (`/refactor`) | Three hand-rolled monkeypatch contexts share one comment; global assignment and monkeypatch are mixed |
| SUGG-006 | Testing | `test/test_io.py:2204` | by hand | Four tests pin the skip report's full text, including where it wraps |
| SUGG-007 | Structure | `test/test_io.py:2271` | restructure (`/refactor`) | Reason-text tests differ only by state and expected substring |
| SUGG-008 | Structure | `test/test_io.py:2576` | restructure (`/refactor`) | May never fire — `_Output` objects built in test bodies are never stopped |
| SUGG-009 | Testing | `test/test_io.py:2585` | test-first (`/tdd`) | Three tests assert which private channel class was chosen rather than what it does |
| SUGG-010 | Clarity | `test/test_io.py:3201` | by hand | The interactivity truth table has no `ids=` |
| SUGG-011 | Testing | `test/test_io.py:3890` | by hand | End-of-input behavior is tested twice in two harness styles |
| SUGG-012 | Clarity | `test/test_io.py:4889` | by hand | Input legs are built from the output-stream mock under `io.StringIO` annotations |
| SUGG-013 | Structure | `test/test_io.py:5535` | restructure (`/refactor`) | Subprocess environment scrubbing is copied three times |
| SUGG-014 | Structure | `test/test_io.py:6452` | restructure (`/refactor`) | The `launches` fixture and edit/shell pairs are duplicated despite `_CHILD_LAUNCHES` |
| SUGG-015 | Clarity | `test/test_io.py:6639` | by hand | The redirected-background class composes two fixture hierarchies with no note on which leg each assertion reads |
| SUGG-016 | Structure | `test/test_io.py:9185` | restructure (`/refactor`) | Progress tests repeat a four-line setup eight times; two differ by one flag |
| SUGG-017 | Style | `test/test_io.py:2174` | by hand | New sentence-length test names sit beside the file's short-name convention |
| SUGG-018 | Clarity | `test/test_string.py:26` | by hand | Twenty-eight strict xfails pin expectations the same commit shows are permanently wrong |
| SUGG-019 | Structure | `test/test_string.py:4758` | restructure (`/refactor`) | The new `test_*_str` tables copy inputs from sibling tables instead of adding a column |
| SUGG-020 | Clarity | `test/test_term.py:444` | by hand | Four classes opt out of the suite's io isolation by shadowing `setup_io` without saying so |
| SUGG-021 | Structure | `test/test_term.py:724` | by hand | Four `YUIO_FORCE_FULL_TERM_SUPPORT` tests sit in the CI-detection class |
| SUGG-022 | Clarity | `test/test_widget.py:596` | by hand | A no-op monkeypatch with a comment naming the wrong cause |

### Review Recommendation

This code can be merged, but the identified warnings should be reviewed first.

## Recommended Changes

### 🟡 Warnings

**WARN-001** `conftest.py:44` The next person who adds a module global to `yuio.term` will see a "previous test didn't clean up" failure in an unrelated test. It surfaces only after a docs example runs, and only on the Windows CI leg. That happens when a sybil example reaches the Windows-only VT-processing path, which caches a flag the test suite asserts is clear. The commit made this reachable: the suite now asserts on twenty globals, and the CI matrix includes Windows on Python 3.14. The root `conftest.py` teardown re-implements `test.conftest._reset_terminal_resolution()` by hand and omits `_VT_PROCESSING_PERFORMED` and `_VT_PROCESSING`, which the shared helper resets. The same file already imports `_install_io_state` from `test.conftest` for setup, so the import path exists. **Fix:** restructure (`/refactor`).

```suggestion
def _teardown(*_args, **_kwargs):
    from test.conftest import _reset_terminal_resolution

    yuio.io.restore_streams()
    yuio.io._output().stop()
    _sybil_monkeypatch.undo()
    _reset_terminal_resolution()
    yuio.io._PROMPT_STATE = None
```

**WARN-002** `test/test_app.py:585` Someone renames a flag in the argument scan in `yuio.term` and both "flags are pinned" tests stay green, so the app and the scan silently disagree. These tests won't catch it, because they compare the option's flags against `COLOR_FLAGS` and `INTERACTIVE_FLAGS`, literals declared a few lines above in the same test file. The comment on each literal says the scan in `yuio.term` must match, but nothing reads that scan. The sibling test at `test/test_app.py:661` does it right by parametrizing over `yuio.term._INTERACTIVE_SETTINGS`. Hoist the flag names into constants in `yuio.term` that both the scan and the test read, or correct the comments to say what the tests check. **Fix:** by hand.

**WARN-003** `test/test_io.py:388` (enclosing member: `TestFirstTouch.setup_io_fresh`, confirmed by reading lines 386-397 in isolation) When a fourth global joins `_OUTPUT`, `_STDERR_CHANNEL` and `_STDOUT_CHANNEL`, six fixtures have to change together and nothing checks that they did. The eight-line `setup_io_fresh` fixture existed once before this commit, in `TestSetup` at line 49. The commit copies it verbatim into `TestFirstTouch`, `TestStringConversion`, `TestConversionIsInvariant` and `TestUnusualStandardStreams` (lines 388, 839, 888, 2850). It also adds a variant in `TestStreamsBoundAtSetup` at 2908 that leans on `restore_wrapped_streams` at 2708, the teardown half copied a seventh time. Move one copy to `test/conftest.py` as a non-autouse fixture and request it from the six classes. **Fix:** restructure (`/refactor`).

**WARN-004** `test/test_io.py:2136` (enclosing member: `TestSkippedQuestionReport.width`, confirmed by reading lines 2133-2172 in isolation) The next person who needs a narrower report in these classes will change the `width` override, see nothing happen, and lose time. This is certain: the override is dead code. `TestSkippedQuestionReport` and `TestWhichConditionTheReportNames` (lines 2136 and 2410) both build `default_term` without `ostream_is_tty`, and the output layer only measures the terminal when it is a tty or supports colors. Otherwise width comes from `Theme.fallback_width`, which is 80. The comment "Wide enough that a report doesn't wrap" is false here, and a test in the same class (line 2281) asserts a wrap at column 80. Setting the override to 12 leaves all 21 tests green. The same comment one class down at line 2342 is correct, because that class sets `ostream_is_tty=True`. Delete both overrides and their comments. This violates comment etiquette rule 3 in `CLAUDE.md`. **Fix:** by hand.

**WARN-005** `test/test_io.py:2565` (enclosing member: `TestWhichChannelsReachTheTaskTerminal`, confirmed by reading lines 2524-2706 in isolation) Someone adding a test that needs its own output layer has six mechanisms to choose from and no way to know which one is the convention. They are: direct `_install_io_state` calls in eleven test bodies, the `destination` fixture at 1102, `setup_io_separate` at 1697, `make_destination` at 2535, `rebuild_default_destination` at 3030, and `make_default_destination` at 9161. Two of those are functionally identical. `TestWhichChannelsReachTheTaskTerminal` repeats the eight-line `_install_io_state(...)` block six times while `make_destination`, which wraps exactly that block and stops what it built, sits forty lines above it and is first used six thousand lines later. Pick one fixture, move it to `test/conftest.py`, and use it everywhere. **Fix:** restructure (`/refactor`).

**WARN-006** `test/test_io.py:3849` (enclosing member: `TestAskNoColor.term`, confirmed by reading lines 3848-3858 in isolation) A change to how a test terminal is built has to be repeated in up to eight places. One missed copy leaves a class that quietly tests a different arrangement. The no-color `term` fixture (`color_support=NONE`, both sides tty, unicode) is re-declared in six new classes (lines 3849, 4487, 4894, 4934, 5057, 5128). The `width` override returning 200 appears eight times (2139, 2345, 2412, 5050, 5153, 5183, 5225, 6596). The `prompt_state` override returning `INPUT_NOT_A_TERMINAL` appears six times (2154, 2363, 2391, 4886, 6118, 6413). `TestPromptStyleLadder` at 4403 already shows the alternative: one fixture parametrized through `request.param`. Give each shape a named module-level fixture and request it. **Fix:** restructure (`/refactor`).

### 🔵 Suggestions

**SUGG-001** **[Docs Update: decision-log.md]** `docs/plans/io-devices-and-channels/artifacts/decision-log.md:116` A reader of the decision log will believe headings get a blank line above them, scoped per destination, and look for tests of it. The code no longer does that: this commit removed heading separation entirely, the changelog says so, and `TestHeadings` at `test/test_io.py:2717` asserts no blank line ever. Neighboring entries D9 and D10 are marked superseded; D8 is not. Mark it superseded by the `separate_headings` removal. **Fix:** by hand.

**SUGG-002** `test/test_app.py:589` A fix applied to one flag's tests and not the other's passes CI, and a third pre-scanned flag would mean a third copy. `TestColorFlag` and `TestInteractiveFlag` contain the same six tests in the same order, identical up to the flag string. Parametrize one class over the option class and its flags, keeping the two value-specific tests apart since their accepted spellings differ. The validator notes that both classes do carry a "no-flag with a value" test today (`test/test_app.py:681`), so no drift has happened yet. **Fix:** restructure (`/refactor`).

**SUGG-003** `test/test_io.py:1021` (enclosing member: `TestPublicationOrder`, confirmed by reading lines 1021-1057 in isolation) Someone adds a local variable after a `_PERFORMED` flag in `yuio.term` and this test fails claiming a gated global was published late. That happens whenever any assignment follows the flag, because `other_lines` collects every `ast.Assign` in the function, locals included. The test also parses `yuio/term.py` from inside `test_io.py`, against the one-test-file-per-module layout. Move it to `test_term.py` and restrict the check to assignments whose targets are `global`-declared names. **Fix:** by hand.

**SUGG-004** `test/test_io.py:1722` (enclosing member: `TestSeparateDestinations`, confirmed by reading lines 1722-1873 in isolation) Adding a fifth stream leg means editing about twenty assertion blocks. Nearly every test built on `_SeparateDestinations` ends with four `assert X.getvalue() == ""` lines with one changed to check the leg that should have output. A helper such as `assert_only(default_ostream, expected, others=[ostream, stdout, stderr])` states the intent once. The repeated form is easy to read, so this is a modest win. **Fix:** restructure (`/refactor`).

**SUGG-005** `test/test_io.py:1879` (enclosing member: `_no_single_terminal`, confirmed by reading lines 1875-1885 in isolation) A fourth author who patches one of the globals the teardown asserts on gets a confusing "this test didn't clean up" failure pointing at the fixture, not at their patch. Three places hit this already and each wrote the same comment: "Own context, since the shared `monkeypatch` undoes too late" (lines 1879, 3273, 5324). The mechanism is that `setup_io` requests `monkeypatch`, so the shared patch unwinds after the fixture's cleanliness asserts. Some fixtures also mix direct global assignment with `monkeypatch.setattr` in one body (5265-5268; `_EXPLICIT_COLOR_SUPPORT = True` at 3059, 3070, 3082, 3098, 9277). They rely on `_reset_terminal_resolution` for cleanup, but `_IN_CI` is not among the globals it resets. Give the early-undo context a shared fixture and pick one patch style per body. **Fix:** restructure (`/refactor`).

**SUGG-006** `test/test_io.py:2204` (enclosing member: `TestSkippedQuestionReport`, confirmed by reading lines 2199-2317 in isolation) Rewording the skip report, or changing where it wraps, breaks four tests for one reason. Lines 2204, 2289, 2301 and 2313 pin the full message text, one of them including a line break at column 80. The team's test strategy chose substring assertions for this message, and other tests in the same class follow that. Keep one exact-text test for the message shape and assert the rest by substring. **Fix:** by hand.

**SUGG-007** `test/test_io.py:2271` (enclosing member: `TestSkippedQuestionReport`, confirmed by reading lines 2271-2303 in isolation) A new skip reason means writing a new test function rather than adding a row. Three tests at 2271-2303 differ only in the prompt state and the expected reason text. The five tests in `TestWhichConditionTheReportNames` at 2425-2489 differ only in `_install_run` keywords and the expected substring. `test_the_report_names_the_question_whatever_shut_the_gate` at 2217 already parametrizes over states; extend that shape to both groups. **Fix:** restructure (`/refactor`).

**SUGG-008** `test/test_io.py:2576` (enclosing member: `TestWhichChannelsReachTheTaskTerminal`, confirmed by reading lines 2565-2706 in isolation) May never fire — today an `_Output` built with background updates off has no thread or exit hook to leak, and no test body passes `enable_bg_updates=True`. Nine test bodies build one through `_install_io_state` and never stop it (2576, 2594, 2613, 2641, 2672, 2694, 8214, 8318, 8345), while three fixtures stop theirs (1122, 1718, 2558). The two stories disagree, and `stop()` is also what flushes lines held by an unresumed suspension. Routing the direct calls through the fixture from WARN-005 resolves this too. The validator's counter-point: the early return in `_ensure_bg_updates` makes the leak unreachable with today's callers. **Fix:** restructure (`/refactor`).

**SUGG-009** `test/test_io.py:2585` (enclosing member: `TestWhichChannelsReachTheTaskTerminal`, confirmed by reading lines 2565-2706 in isolation) Renaming or merging the private `_TtyChannel` class breaks three tests without any behavior changing. Lines 2585, 2603 and 2623 assert `isinstance(yuio.io.stderr, yuio.io._TtyChannel)` or its negation. The other tests in the class (2625 onward) check the observable outcome instead: the task line is erased before a write, or a suspension holds output. Replace the three class checks with the behavior they stand for. **Fix:** test-first (`/tdd`).

**SUGG-010** `test/test_io.py:3201` (enclosing member: `TestInteractive.test_every_condition_has_to_hold`, confirmed by reading lines 3196-3240 in isolation) When the interactivity rule breaks in CI, the failure reads `[True-False-False-False-False-False]` and someone has to cross-check six booleans against the parameter order. The eleven-row table has no `ids=`; the same file passes `ids=` at 2221 and 5334. Add short names such as `all-true`, `ci-only`, `no-console`. **Fix:** by hand.

**SUGG-011** `test/test_io.py:3890` (enclosing member: `TestAskNoColor`, confirmed by reading lines 3886-3917 in isolation) A change to end-of-input handling fails six tests in two places for one cause. `TestAskNoColor.test_end_of_input*` (3890-3916, through the mocker's `expect_istream_readline("")`) and `TestPlainPromptReads.test_end_of_input_*` (4967-4979, through a real buffer) each cover the same three behaviors: raise without a default, take `default`, ignore `default_interactive`. Both groups are new. Keep the real-buffer group, which also covers mid-retry and blank lines, and drop the mocker copies. **Fix:** by hand.

**SUGG-012** `test/test_io.py:4889` (enclosing member: `TestAskWhereNobodyIsWatching.answers`, confirmed by reading lines 4883-4923 in isolation) A reader checking whether a test reads or writes a leg has to open the mock class to find out. Fixtures named `answers` and `tty_istream`, annotated `io.StringIO`, return `_MockedOStream` and are installed as input streams (4889, 4930, 5053, 5227, 5252). The suite has `_MockedIStream` for input legs, and using the output mock also drops the read-only guard the input mock provides. Annotate them as `_t.TextIO` and add one line saying a writable buffer is used so the test can seed several lines and read back how far the prompt got. **Fix:** by hand.

**SUGG-013** `test/test_io.py:5535` (enclosing member: `_run_as_a_job`, confirmed by reading lines 5499-5634 in isolation) Adding a variable to the "clean child environment" set means editing three places, or a subprocess test inherits it from the developer's shell. The scrub (set `PYTHONPATH`, drop `FORCE_COLOR`, `YUIO_FORCE_FULL_TERM_SUPPORT`, `CI` and every vendor marker, apply extras) is written in `run_isolated_snippet` at `test/conftest.py:395`, in `_run_with_merged_streams` at `test/test_io.py:2752`, and in `_run_as_a_job` at 5535. Extract one `clean_child_env(extra)` helper. **Fix:** restructure (`/refactor`).

**SUGG-014** `test/test_io.py:6452` (enclosing member: `TestChildProcessWithoutATerminalOnOutput.launches`, confirmed by reading lines 6432-6483 in isolation) A change to how launches are recorded means editing three fixtures and five stubs. The `launches` fixture is defined identically at 6452, 6491 and 6556, and the `subprocess.CompletedProcess(args, 0)` stub appears five times. `_CHILD_LAUNCHES` at 6404 exists to parametrize edit against shell, yet three edit/shell pairs are still separate tests (6309 and 6671, 6387 and 6396, 6415 and 6423). The test bodies at 6463-6482 and 6501-6520 are identical apart from fixtures. Make `launches` a module-level fixture and put every edit/shell pair on `_CHILD_LAUNCHES`. **Fix:** restructure (`/refactor`).

**SUGG-015** `test/test_io.py:6639` (enclosing member: `TestABackgroundedChildProcessOnARedirectedDestination`, confirmed by reading lines 6639-6668 in isolation) If this test fails, working out which leg was wrong starts with walking five levels of fixture inheritance. The class composes `_SeparateDestinations` and `_BackgroundedEdit`, so `pauses` samples `ostream` (a real file from `_EditTest`) while the assertions read `default_ostream`. The validator confirmed there is no real conflict: each fixture has exactly one provider. A two-line class comment naming which stream each assertion observes is enough. **Fix:** by hand.

**SUGG-016** `test/test_io.py:9185` (enclosing member: `TestProgressFollowsDefaultChannel`, confirmed by reading lines 9150-9412 in isolation) Every new progress test starts by copying four lines of setup. Eight tests build a destination, freeze the clock and count renders in the same order. The colorless case at 9290 and the non-tty case at 9317 differ by one `Term` flag. A fixture returning the destination and its render counter, parametrized over the term, collapses most of the class. **Fix:** restructure (`/refactor`).

**SUGG-017** `test/test_io.py:2174` (enclosing member: `TestSkippedQuestionReport`, confirmed by reading lines 2174-2337 in isolation) The file now reads in two voices. The pre-existing tests use short names (`test_simple`, `test_info`, `test_default`); the new ones use full sentences such as `test_the_report_goes_to_the_destination_the_question_would_have_used` and `test_the_child_gets_the_destination_rather_than_the_controlling_terminal` (2174, 5284, 6566). Either is fine on its own. Pick one for new tests in this file, or accept the split knowingly. **Fix:** by hand.

**SUGG-018** `test/test_string.py:26` A reader cannot tell whether the twenty-eight xfail'd parameters are work waiting on something or dead weight. `_DEFERRED_APPEARANCE` is a strict xfail whose reason says plain `str()` no longer renders with capabilities, and the same commit's `TestStrWithoutTheOutputLayer` at 7235 asserts the new correct value. Strict xfail means each old expectation must keep failing. Either record the trigger that would reopen them, or delete the marked parameters, since the new `test_*_str` tables already carry the correct expectations. **Fix:** by hand.

**SUGG-019** `test/test_string.py:4758` A case added to a colorized table gets no plain `str()` coverage unless someone remembers the second table. The new `test_*_str` tables (4758, 4850, 5350 and others) copy their `(value, kwargs)` rows from the sibling colorized tables. Add an `expected_str` column to the existing tables so one row drives both assertions. The split itself is the right call. **Fix:** restructure (`/refactor`).

**SUGG-020** `test/test_term.py:444` Someone renames one of these fixtures and the class silently regains the full io setup, mocked terminal and all. Four classes (444, 621, 791, 851; three new in this commit) define an autouse fixture named `setup_io`, which shadows the conftest autouse fixture of the same name. It switches off the mocked terminal, the output layer, the channels and the leak assertions. Two of them are a bare `yield` plus `_reset_terminal_resolution()`, whose only net effect is the override. Nothing in the name or a comment says "opt out". The validator's counter-point: `TestFindTty` used this idiom before the commit, so the pattern is inherited and the commit only spread it. Give the opt-out a name such as `no_shared_io_setup` and a one-line comment. **Fix:** by hand.

**SUGG-021** `test/test_term.py:724` Someone looking for the `YUIO_FORCE_FULL_TERM_SUPPORT` tests will not look in a class about CI detection. Four `test_forcing_full_support_*` tests at 724-768 exercise `get_term_from_stream`, not `detect_ci`. Move them to their own class. **Fix:** by hand.

**SUGG-022** `test/test_widget.py:596` The next reader learns that `setup_io` overrides render sizes, which it does not. The line `monkeypatch.setattr(yuio.widget.RenderContext, "_override_wh", None)` is a no-op: the class default is already `None`, and `setup_io` patches `get_tty_size`, never `_override_wh`. Deleting both lines leaves the test green. This violates comment etiquette rules 2 and 3 in `CLAUDE.md`. **Fix:** by hand.

### 🟡 YAGNI

> These findings will not be corrected unless explicitly requested. They are documented so the team can decide consciously whether to keep, simplify, or defer the items.

**YAGNI-001** **[Symmetry / completeness tests]** `test/test_io.py:3208` — Rows 7 to 11 of the interactivity truth table test two- and three-condition combinations after rows 2 to 6 already show each condition alone is decisive. Evidence test fails: no incident or dependency; the table's own comment states the claim rows 2 to 6 prove. Simpler form: six rows with `ids=`. Reopen / keep when: `interactive()` stops being a plain conjunction.

**YAGNI-002** **[Defensive guard at a trusted internal boundary]** `test/test_io.py:5851` — `test_a_job_that_cannot_be_backgrounded_is_rejected` tests the harness's own `ValueError` guard by looping over three mode dicts. Evidence test fails: the only caller is a test author who would see the harness fail at once. Simpler form: keep the guard, drop the test. Reopen / keep when: the harness has silently accepted an impossible mode and caused a real failure.

**YAGNI-003** **[Single-implementation interface]** `test/test_io.py:2524` and `9150` — `MakeDestination` and `MakeDefaultDestination` are `Protocol` classes each describing exactly one fixture callable. Evidence test fails: no second implementation and no public API. Simpler form: one shared fixture in `test/conftest.py` annotated `_t.Callable[..., yuio.io._Output]`. Reopen / keep when: a second factory shape has to satisfy the same protocol.

**YAGNI-004** **[Symmetry / completeness tests]** `test/test_term.py:291` and `386` — The `test_parse_color_setting_*` and `test_parse_interactive_setting_*` helper tests repeat spellings (`maybe`, `y`, `n`, `t-r-u-e`) the flag tables at 344 and 414 already exercise. Evidence test fails: no regression cited. Simpler form: keep helper tests only for shapes the flag tables cannot express, such as casefolding and the `ansi_256`/`ansi-256`/`ansi256` spellings. Reopen / keep when: a spelling regression is named that only the helper layer would catch.

**YAGNI-005** **[Tests for behavior the project does not own]** `test/test_conftest.py:12` — `TestMockedOStream` and `TestMockedIStream` assert that `fileno()` raises `io.UnsupportedOperation`, which is inherited `io.StringIO` behavior. Evidence test fails: no incident. Simpler form: drop these two classes; the other two classes in the file pin the device-sharing premise and should stay. Reopen / keep when: either mock stops inheriting from `io.StringIO` or `_t.TextIO`.

**YAGNI-006** **[Speculative configuration knob]** `test/test_io.py:5510` — `_run_as_a_job` takes eight keyword knobs; `typed` is never overridden by any caller and `osc_queries` is set by exactly one. Evidence test fails: no caller needs the default to vary. Simpler form: inline the typed text and keep `osc_queries` only if its one caller cannot express the case otherwise. Reopen / keep when: a second test needs different typed input.

## ✅ What's Good

- The three-leg `_SeparateDestinations` base is the right shape: the default channel, the terminal and the standard streams are built once and inherited. Every test asserts on buffer or file contents rather than fixture internals. The validator traced its teardown order with `pytest --setup-show` and it is correct.
- The job-control harness earns its complexity. Session leadership, process groups and `SIGTTOU` cannot be mocked faithfully, each test's snippet is distinct, and the harness has its own reach and isolation tests.
- Coverage is complete against the change's committed behavior:
  - all eight prompt states
  - the full interactivity truth table
  - child-stream pinning for both `edit` and `shell`, checked through three keyword arguments rather than a full call signature
  - a process-isolated check that importing `yuio.io` touches nothing
- `test_term.py` deletes about five hundred lines of commented-out superseded parametrizations instead of leaving them, and `test_string.py` splits plain `str()` rendering into its own parametrized tests.
- The suite's twenty "previous test didn't clean up" assertions turn cross-test pollution into an immediate, attributable failure, and they cover every global this commit added.
