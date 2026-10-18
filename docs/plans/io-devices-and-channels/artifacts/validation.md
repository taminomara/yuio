# Validation of code-review findings — commit f183b9b ("IO devices and channels")

Adversarial validation pass. Default posture: every finding is wrong until the
code proves it right. Verdicts below are **Confirmed**, **Partially
Refuted**, or **Refuted**, each with file:line counter-evidence where not
fully confirmed.

## WARN-001 — root conftest.py teardown misses `_VT_PROCESSING*` reset

**Verdict: Confirmed**

- `conftest.py:48-62` (`_teardown`) does not reset `yuio.term._VT_PROCESSING_PERFORMED`
  / `_VT_PROCESSING`, while `test/conftest.py:238-250` (`_reset_terminal_resolution`,
  new in this commit — see `git show f183b9b -- test/conftest.py` hunk at line 113)
  does reset them, and `test/conftest.py:308` asserts
  `_VT_PROCESSING_PERFORMED is False` at the start of every test.
- Reachability, which the finding itself flagged as "unverified on Windows," was
  checked directly: `yuio/term.py:1180` gates an `elif os.name == "nt":` block
  that defines the real `_enable_vt_processing()` (lines 1296-1312), the only
  function that ever sets these two globals to non-default values; the
  non-Windows branch (`yuio/term.py:1335`, `# pragma: no cover`) never touches
  them. `get_term_from_stream` calls `_enable_vt_processing()` whenever
  `os.name == "nt"` (`yuio/term.py:674`, `720`).
- `.github/workflows/ci.yaml:21-24` runs the `test` job on `windows-latest`
  (alongside ubuntu/macos), and CLAUDE.md states `poe test` runs on Python
  3.14 — the same version gate (`sys.version_info >= (3, 14)`) that activates
  the sybil `_setup`/`_teardown` pair in `conftest.py:16`. So the failure mode
  the finding describes (a Windows, Python-3.14 doctest run leaving
  `_VT_PROCESSING_PERFORMED` cached `True`, then tripping the next real test's
  assertion) is reachable in this project's actual CI matrix, not a
  hypothetical platform.
- Also confirmed both `_reset_terminal_resolution` and the root conftest
  rewrite were introduced by this same commit (`git show f183b9b -- conftest.py`
  and `-- test/conftest.py`), so this is a same-commit drift, not inherited
  pre-existing code.

## WARN-002 — `setup_io_fresh` fixture copied 6 times

**Verdict: Confirmed**

- Verbatim fixture body (reset three globals, yield, `restore_streams()` +
  conditional `stop()`) appears at `test/test_io.py:49` (`TestSetup`,
  pre-existing per `git show f183b9b^:test/test_io.py`), and newly at `:388`
  (`TestFirstTouch`), `:839` (`TestStringConversion`), `:888`
  (`TestConversionIsInvariant`), `:2850` (`TestUnusualStandardStreams`), plus a
  teardown-only variant `restore_wrapped_streams` at `:2708-2714` reused by
  `TestStreamsBoundAtSetup` (`:2908`). This commit takes duplication from 1
  copy to 6.

## WARN-003 — inert `width` override in two classes

**Verdict: Confirmed (verified by mutation test)**

- `test/test_io.py:2147-2150` (`TestSkippedQuestionReport.default_term`) and
  `:2415-2418` (`TestWhichConditionTheReportNames.default_term`) build a `Term`
  with no `ostream_is_tty`/`color_support` override, so both default to
  `ostream_is_tty=False`, `color_support=NONE` (`yuio/term.py:310-318`).
  `yuio/io.py:760-762` only calls `get_tty_size` (which is what the `width`
  fixture feeds) `if term.ostream_is_tty or term.supports_colors` — false
  here, so `width` falls back through to `Theme.fallback_width` (80).
- Reproduced directly: changed `return 200` to `return 12` at
  `test/test_io.py:2139` and `:2412`, ran
  `uv run pytest test/test_io.py -k "TestSkippedQuestionReport or TestWhichConditionTheReportNames"`
  — all 19 tests still pass, including
  `test_a_gate_shut_by_a_detected_ci_run_names_it_and_wraps_saying_so`
  (`:2281-2292`), which asserts a wrap at column 80 even with `width` mutated
  to 12. File reverted after the test (`git diff --stat` empty).

## WARN-004 — flag-pinning test doesn't read the actual scanned literals

**Verdict: Confirmed**

- `test/test_app.py:609-610` compares `yuio.app._ColorOption().flags` only
  against a same-file literal `COLOR_FLAGS` (`:586`). `_ColorOption._FLAG`/
  `_NEGATIVE_FLAG` are independently hardcoded in `yuio/app.py:1680-1681`, and
  the actual `sys.argv` pre-scan literals live in `yuio/term.py:953,955`
  (`elif arg in ("--color", "--force-color")` / `"--no-color"`). Nothing ties
  the test to the term.py literals; renaming them would not fail
  `test_recognized_flags_are_pinned`.
- Confirmed the whole block (`COLOR_FLAGS`, `TestColorFlag`,
  `test_recognized_flags_are_pinned`) is new in this commit
  (`git show f183b9b -- test/test_app.py`, hunk starting at diff line 55).

## WARN-005 — six overlapping io-state install mechanisms

**Verdict: Confirmed**

- Confirmed all cited call sites (`test/test_io.py:2576, 2594, 2613, 2641,
  2672, 2694, 3014, 3043, 8214, 8318, 8345`) and fixtures (`destination` at
  `:1103`, `setup_io_separate` at `:1699`ish/`:1697`, `MakeDestination`/
  `make_destination` at `:2524-2559`, `rebuild_default_destination` at
  `:3031-3056`, `MakeDefaultDestination`/`make_default_destination` at
  `:9150+`).
- `make_destination` (`:2536-2559`) and `rebuild_default_destination`
  (`:3031-3056`) both wrap `_install_io_state` in a closure that appends to a
  list and `stop()`s everything on teardown — functionally the same pattern
  under different names/signatures.
- `TestWhichChannelsReachTheTaskTerminal` (`:2565`) sits 41 lines below
  `make_destination` and does not use it, instead repeating the 8-line
  `_install_io_state(...)` block 6 times (`:2576, 2594, 2613, 2641, 2672,
  2694`).

## WARN-006 — `setup_io` name-shadowing autouse fixture in test_term.py

**Verdict: Confirmed, with one caveat**

- Confirmed 4 classes define a local autouse fixture literally named
  `setup_io` (`test/test_term.py:446` `TestFindTty`, `:621`
  `TestColorSupportFromStream`, `:793` `TestInterrogationFailure`, `:852`
  `TestTtySize`), which shadows the module-scope autouse `setup_io`
  (`test/conftest.py:290-369`).
- Caveat: `TestFindTty.setup_io` is **pre-existing** — it was present before
  this commit (`git show f183b9b^:test/test_term.py:311-318`) with a
  hand-rolled teardown that this commit simplified to call
  `_reset_terminal_resolution()`. So the shadowing idiom itself is not new;
  what this commit does is copy it into 3 new classes
  (`TestColorSupportFromStream`, `TestInterrogationFailure`, `TestTtySize`,
  none of which existed pre-commit — confirmed via
  `git show f183b9b^:test/test_term.py | grep -c class<name>` returning
  nothing), taking the prevalence from 1 instance to 4 and increasing the risk
  that a reader trusts the module-level `setup_io` docstring/behavior without
  noticing the override.

## WARN-007 — repeated no-color `term`/`width`/`prompt_state` fixture bodies

**Verdict: Confirmed**

- The near-identical `color_support=NONE, ostream_is_tty=True,
  istream_is_tty=True, is_unicode=True` `term` fixture body was found at all
  six cited locations (`test/test_io.py:3849, 4487, 4894, 4934, 5057, 5128`).
- `return 200` for a `width` override appears at exactly the 8 cited lines
  (`2139, 2345, 2412, 5050, 5153, 5183, 5225, 6596`); `prompt_state` returning
  `INPUT_NOT_A_TERMINAL` appears at 6 locations matching the cited set
  (`2153/54, 2362/63, 2390/91, 4885/86, 6117/18, 6412/13`).
- `TestPromptStyleLadder` (`:4402-4418`) does show the alternative: an
  `indirect=True` parametrized `term` fixture reading `request.param`.

## SUGG-001 — end-of-input tested twice with two harnesses

**Verdict: Confirmed**

- `TestAskNoColor` (`io_mocker`-based, `test_end_of_input` `:3890`,
  `test_end_of_input_with_a_default` `:3903`,
  `test_end_of_input_prefers_the_unattended_default` `:3909`) and
  `TestPlainPromptReads` (`test_end_of_input_without_a_default_raises`
  `:4967`, `test_end_of_input_takes_the_unattended_default` `:4971`,
  `test_end_of_input_does_not_fall_back_to_the_enter_value` `:4977`) both
  cover raise-without-default / take-default / prefer-unattended-default, via
  different harnesses (mocked screen+readline vs. a real `answers` buffer).
  Both classes are new in this commit.

## SUGG-002 — `launches` fixture / `CompletedProcess` stub / unparametrized edit-shell pairs

**Verdict: Confirmed**

- `launches` fixture defined identically 3 times (`:6452, 6491, 6556`);
  `subprocess.CompletedProcess(args, 0)` stub appears 5 times (`:6457, 6496,
  6541, 6561, 6607`); `_CHILD_LAUNCHES` (`:6404`) is used to parametrize 5
  classes but 3 edit/shell pairs remain hand-written as separate tests,
  confirmed at the exact cited line pairs: `test_edit`/`test_shell` at
  `:6309`/`:6671` (`TestEditWithoutFileDescriptors`/
  `TestShellWithoutFileDescriptors`), `:6387`/`:6396`
  (`TestEditWithNonDescriptorFileno`/`TestShellWithNonDescriptorFileno`), and
  `:6415`/`:6423` (`test_the_editor_is_not_launched`/
  `test_the_shell_is_not_launched` in `TestChildProcessWhereNobodyIsWatching`).

## SUGG-003 — repeated "everything else stayed empty" block

**Verdict: Confirmed**

- `test/test_io.py:1722-1873` (`TestSeparateDestinations`) contains 27
  occurrences of `getvalue() == ""` in that range, consistent with the
  3-empty-asserts-per-test pattern the finding describes recurring across
  `_SeparateDestinations` subclasses (e.g. `:1732-1734`, `:1746-1748`).

## SUGG-004 — `TestColorFlag`/`TestInteractiveFlag` duplication

**Verdict: Partially Refuted**

- The core claim (six near-identical tests per class, parametrize candidate)
  is confirmed: both `TestColorFlag` (`:589-639`) and `TestInteractiveFlag`
  (`:646-698`) have 6 test methods with matching structure.
- The specific supporting claim — "`test_no_color_with_a_value_is_reported`
  has no exact interactive counterpart, showing drift already" — is
  **false**. `test/test_app.py:681` defines
  `test_no_interactive_with_a_value_is_reported`, an exact structural
  counterpart (`--no-interactive=true` → exit code 1) to
  `test_no_color_with_a_value_is_reported` (`:622`, `--no-color=true` → exit
  code 1). There is no drift at this pair; the six tests in each class line up
  1:1. The parametrize suggestion itself still stands, but the cited evidence
  for "drift already" should be dropped or corrected.

## SUGG-005 — `TestProgressFollowsDefaultChannel` setup repetition

**Verdict: Confirmed**

- Class at `test/test_io.py:9160` has exactly 8 `test_` methods (counted:
  `awk` over the class body). The four-line setup
  (`make_default_destination(...)`, `_FrozenClock(monkeypatch)`,
  `_count_renders(...)`) recurs across them; `test_a_colorless_default_channel_stops_progress_though_its_stream_is_a_terminal`
  (`:9290`) and its non-tty sibling differ only by one `Term` flag, matching
  the finding's parametrize-candidate claim.

## SUGG-006 — parametrize candidates in skip-report tests

**Verdict: Confirmed**

- `TestWhichConditionTheReportNames`'s five tests (`:2425-2489`) differ only
  in the `_install_run` kwargs and the expected substring (confirmed by
  reading all five bodies). `test_the_report_names_the_question_whatever_shut_the_gate`
  (`:2217-2235`) already demonstrates the parametrized alternative with
  `ids=["output-not-a-terminal", "split-device"]`.

## SUGG-007 — skip-report text pinned as exact full text against documented strategy

**Verdict: Confirmed**

- Confirmed full-text `==` assertions (including a wrap at column 80) at
  `:2204-2207`, `:2289-2292`, `:2301-2303`, `:2313-2316`, while other tests in
  the same class use substring checks (`:2215`, `:2235`, `:2331-2333`).
- Corroborated against the project's own planning artifact:
  `docs/plans/io-devices-and-channels/artifacts/test-strategy.md:430` states
  the skip-report text is "deliberately tested by substring/presence rather
  than full-text snapshot to avoid brittleness on routine copy edits." The
  shipped tests in `TestSkippedQuestionReport` deviate from the team's own
  documented strategy for exactly this message.

## SUGG-008 — env-sanitizing block duplicated a third time

**Verdict: Confirmed**

- Identical `env.pop(...)`/`_CI_ENV_VARS` loop pattern found at
  `test/conftest.py:395-400` (`run_isolated_snippet`), `test/test_io.py:5533-5539`
  (`_run_as_a_job`), and a third copy at `test/test_io.py:2752-2758`
  (`_run_with_merged_streams`).

## SUGG-009 — `_Output` objects never `stop()`ped in test bodies

**Verdict: Partially Refuted**

- The underlying facts are confirmed: `_install_io_state` return values are
  discarded without `.stop()` at all 9 cited lines (spot-checked `:8214,
  :8318, :8345`), and `yuio/io.py:5054-5055` (`_ensure_bg_updates`) does
  return early `if not self._enable_bg_updates`, which is `False` at every
  cited call site.
- However, the finding's own rationale is explicitly hedged ("Rationale
  hedges: 'The day someone passes enable_bg_updates=True...'") and the impact
  is entirely hypothetical: no cited call site, and no other caller found via
  grep, currently passes `enable_bg_updates=True` in these test bodies. Per
  the calibration directive ("do not raise theoretical concerns... or
  hypothetical scaling problems"), this should be scoped down to a pure
  duplication/consistency note rather than framed as a live leak risk — today
  it has zero behavioral impact.

## SUGG-010 — `isinstance(..., _TtyChannel)` checks instead of behavior

**Verdict: Confirmed**

- Confirmed isinstance-only assertions at `:2585`, `:2603-2604`,
  `:2621-2622` in `TestWhichChannelsReachTheTaskTerminal`, while
  `test_a_standard_output_stream_on_the_task_terminal_is_sequenced` (`:2625`)
  and later tests in the same class assert observable write-ordering behavior
  directly (task-erase-before-write sequencing, `:2659-2662`), confirming the
  contrast the finding draws.

## SUGG-011 — AST-parsing cross-module test with a local-assignment false-positive risk

**Verdict: Confirmed**

- `test/test_io.py:1021-1057` (`TestPublicationOrder`) parses
  `yuio.term.__file__`'s source from within `test_io.py`, in tension with the
  project's test-file-per-module layout convention noted in CLAUDE.md.
- `assigns = [n for n in ast.walk(func) if isinstance(n, ast.Assign)]`
  (`:1032`) walks the *entire* function body (including nested blocks), so
  `other_lines` (`:1044`) is not filtered to global/gated-name assignments —
  any local variable assigned after the `_PERFORMED` flag line in one of the 5
  checked functions would fail the test with the message "assigns a gated
  global after publishing its flag" (`:1046`), which would misdescribe an
  unrelated local as a global-ordering bug.

## SUGG-012 — no-op `monkeypatch.setattr(..., "_override_wh", None)`

**Verdict: Confirmed (verified by mutation test)**

- `yuio/widget.py:481` shows `RenderContext._override_wh: tuple[int, int] |
  None = None` as the class default, and no other fixture in
  `test/test_widget.py` sets it to a non-`None` value before this test runs.
- Reproduced: removed the comment + `monkeypatch.setattr(...)` line at
  `test/test_widget.py:596-597` and re-ran
  `uv run pytest test/test_widget.py -k test_the_canvas_measures_the_terminal_it_draws_on`
  — passed unchanged. File reverted (`git checkout -- test/test_widget.py`).
  The comment's attribution ("Undo the size override from `setup_io`") is
  also misleading: `setup_io` (`test/conftest.py:327-330`) patches
  `yuio.term.get_tty_size`, not `_override_wh`; the actual "undo" happens via
  the local `monkeypatch.setattr(yuio.term, "get_tty_size", spy)` two lines
  below.

## SUGG-013 — hand-rolled `MonkeyPatch.context()` blocks / mixed global-patch styles

**Verdict: Confirmed**

- The exact comment "Own context, since the shared `monkeypatch` undoes too
  late." appears at all three cited lines (`:1879, 3273, 5324`).
- Confirmed direct-assignment/`monkeypatch.setattr` mixing at
  `test/test_io.py:5265-5269` (`_TTY_OSTREAM`, `_COLOR_SUPPORT` assigned
  directly; `_IN_CI`, `_may_stop_on` via `monkeypatch.setattr`), and direct
  `_EXPLICIT_COLOR_SUPPORT = True` assignment at the 5 cited lines (`:3059,
  3070, 3082, 3098, 9277`). `_IN_CI` is indeed absent from
  `_reset_terminal_resolution` (`test/conftest.py:238-250`), though at the one
  site checked it's set via `monkeypatch.setattr` (self-cleaning), so this
  particular detail describes a true fact without demonstrating an active
  cleanup bug.

## SUGG-014 — CI-forcing tests misplaced in `TestCiDetectionReadsValues`

**Verdict: Confirmed**

- `test/test_term.py:680` (`TestCiDetectionReadsValues`) contains 4
  `test_forcing_full_support_*` tests at exactly the cited lines
  (`:724-731, 733-741, 743-750, 752-759`, i.e. within the `724-768` range),
  about `YUIO_FORCE_FULL_TERM_SUPPORT`/`get_term_from_stream`, distinct from
  the class's other tests which call `detect_ci()`/`detect_ci_color_support()`.
  Confirmed all four are new in this commit and the class was newly
  introduced (no matching class pre-commit).

## SUGG-015 — `answers`/`tty_istream` fixtures annotated `io.StringIO`, built from `_MockedOStream`

**Verdict: Confirmed**

- Confirmed at the cited fixtures (`:4890-4892` `TestPlainPromptReads.answers`
  “On the terminal's device...” style, `:5053-5056`, `:5227-5229`,
  `:5252-5256` `tty_istream`) — bodies return `_MockedOStream(...)`.
  `test/conftest.py:1340` confirms `_MockedOStream(io.StringIO)`, so the
  `-> io.StringIO` annotation is not a type error, but `test/conftest.py:1245`
  shows the suite has a purpose-built `_MockedIStream(_t.TextIO)` for input
  legs — it is read-only (`writable()` returns `False`, `write()` raises
  `io.UnsupportedOperation`, `:1273-1277`) — so using `_MockedOStream` for
  these input-role fixtures is not just a naming mismatch: it silently drops
  the guard against the code under test writing to what should be a read-only
  input stream.

## SUGG-016 — MRO-dependent fixture resolution in `TestABackgroundedChildProcessOnARedirectedDestination`

**Verdict: Partially Refuted**

- Confirmed the class composes two mixins (`_SeparateDestinations`,
  `_BackgroundedEdit`) at `:6640-6642`, and that `pauses`
  (`:6598-6618`, in `_BackgroundedEdit`) reads `ostream`, which comes from
  `_EditTest.ostream` (`:6189-6193`, a real file), while the test body reads
  `default_ostream` from `_SeparateDestinations` (`:6659, 6667`).
- The specific claim "which fixture wins is MRO-dependent and undocumented"
  for `width`/`ostream` does not hold up: `_SeparateDestinations`
  (`test/test_io.py:1657-1717`, read in full) defines neither `ostream` nor
  `width` — only `default_ostream`, `default_istream`, `default_term`,
  `default_mocker`, `setup_io_separate`. `width` is defined exactly once, in
  `_BackgroundedEdit` (`:6593-6596`); `ostream` is defined exactly once, in
  `_EditTest` (`:6189-6193`). With only one provider each, there is no
  competing definition for pytest/Python's MRO to arbitrate between — the
  resolution is unambiguous, not "MRO-dependent." The softer point (composing
  two independently-designed mixin hierarchies raises cognitive load) has
  some merit, but the concrete ambiguity claim is incorrect.

## SUGG-017 — strict `xfail` pinning wrong expectations with no reopen trigger

**Verdict: Confirmed**

- `_DEFERRED_APPEARANCE = pytest.mark.xfail(reason=..., strict=True)` is new
  in this commit (`test/test_string.py:26-29`; 0 matches in
  `git show f183b9b^:test/test_string.py`), applied 27 times (28 total
  occurrences including the definition, matching "~28").
- `TestStrWithoutTheOutputLayer` (`:7235-7247`, new, at the end of the file)
  demonstrates the current/correct behavior ("With no capabilities the ruler
  has no glyph, so it renders as spaces" — `:7237-7238`), corroborating that
  the `_DEFERRED_APPEARANCE`-marked rows compare against the old, colorized
  expectations, permanently pinned wrong with `strict=True` and no tracking
  reference.

## SUGG-018 — new `*_str` parametrize tables duplicate rows instead of adding a column

**Verdict: Confirmed**

- Confirmed `TestFormat.test_format` (`:4740-4757`, `args` column:
  `("",), ("%s",), ("%s", 10), ("%s %r", 10, "asd"), ("%s", _s(Color.FORE_BLUE, "qux"))`)
  and `test_format_str` (`:4758-4770`) use the identical 5 `args` tuples, in
  the same order, in a separate parametrize table with only `expected_str`
  differing. Same pattern confirmed at `TestRepr`'s `test_repr`/`test_repr_str`
  (`:4850-4871`). A row added to one table has no mechanism forcing addition
  to the other.

## SUGG-019 — 11-row boolean table with no `ids=`

**Verdict: Confirmed**

- `test/test_io.py:3200-3215` (`TestInteractive.test_every_condition_has_to_hold`)
  is an 11-row, 6-column boolean parametrize table with no `ids=` kwarg.
  Confirmed `ids=` used elsewhere in the same file: `:2223`
  (`ids=["output-not-a-terminal", "split-device"]`) and `:5334`
  (`ids=["terminal", "file"]`).

## SUGG-020 — `RcCompare`/`_render_screen` pre-existing bugs

**Verdict: Refuted (as predicted by the finding's own calibration note)**

- `git blame` on all three cited spans (`test/conftest.py:1403-1407`,
  `:1477`, `:1680-1686`) attributes every line to commit `f2156274` ("Tests
  and fixes for `RenderContext`"), dated 2026-01-30 — months before f183b9b
  (2026-09-24). `git show f183b9b -- test/conftest.py` touches none of these
  lines. The bug (duplicate `(self.colors, "colors")` tuple, `urls_is_space`
  typo, `J`-handler not truncating `urls`) is real but entirely pre-existing
  and untouched by the reviewed commit, and it is a cosmetic gap in a test
  harness comparison helper rather than a defect that is "critical
  irrespective of who introduced it." Per calibration directive (b), this
  does not belong in the findings for this review — exactly as the finding's
  own text anticipated.

## SUGG-021 — decision-log D8 not marked superseded despite shipped behavior change

**Verdict: Confirmed**

- `docs/plans/io-devices-and-channels/artifacts/decision-log.md:116-129` (D8)
  states headings get a blank line above them when something was already
  written to that destination, and is not marked "Superseded" (contrast with
  D9 immediately below it at `:130-132`, which is explicitly marked
  "**Superseded**").
- `test/test_io.py:2717-2743` (`TestHeadings`, all three tests: printed first,
  after other output, two in a row) asserts **no** blank line in any case.
- `CHANGELOG.md:151-155` documents the removal outright: "A heading is
  printed with no blank line before or after it."
- Confirmed this commit actively edited `decision-log.md` (added
  "Superseded" annotations to other entries, e.g. D9, in the same diff —
  `git show f183b9b -- docs/plans/io-devices-and-channels/artifacts/decision-log.md`)
  but did not update D8, so this is an omission introduced by this commit,
  not a stale artifact left over from planning.

## SUGG-022 — mixed sentence-length/short test-name style

**Verdict: Confirmed**

- Confirmed sentence-length names at the three cited lines
  (`test_the_report_goes_to_the_destination_the_question_would_have_used`
  `:2174`,
  `test_the_resume_notice_goes_to_the_destination_and_not_to_the_terminal`
  `:5284`,
  `test_the_child_gets_the_destination_rather_than_the_controlling_terminal`
  `:6566`), all three new in this commit (0 matches in
  `git show f183b9b^:test/test_io.py`).
- Confirmed short-name convention pre-dates this commit: `test_simple`
  (`:1331`, pre-existing at old `:269`) and `test_info` (`:1343`, pre-existing
  at old `:281`).

## SUGG-023 — `_run_as_a_job`'s unused/rarely-used knobs

**Verdict: Confirmed**

- `test/test_io.py:5499-5510` defines `_run_as_a_job` with exactly 8 keyword
  parameters (`foreground, answers, controlling_terminal, session_leader,
  split_devices, env_extra, osc_queries, typed`). `typed: str = "Hii~\n"`
  (`:5510`) has zero callers passing `typed=` (grep across the file: 0
  matches). `osc_queries=True` is passed by exactly one caller (`:5961`).

---

# Summary Table

| ID | Verdict | One-line reason | Counter-evidence (if not Confirmed) |
|---|---|---|---|
| WARN-001 | Confirmed | Real drift, and reachable via Windows+3.14 CI leg | — |
| WARN-002 | Confirmed | 6 verbatim copies of one fixture body | — |
| WARN-003 | Confirmed | Verified by mutation: width override is dead code in 2 classes | — |
| WARN-004 | Confirmed | Pinning test never reads the actual scanned literals | — |
| WARN-005 | Confirmed | 6 independent io-state install mechanisms confirmed | — |
| WARN-006 | Confirmed | 3 of 4 shadowing classes are new; caveat noted | `test/test_term.py:444-451` (pre-existing idiom) |
| WARN-007 | Confirmed | Exact fixture-body/line-count matches | — |
| SUGG-001 | Confirmed | Two harnesses testing the same 3 behaviors | — |
| SUGG-002 | Confirmed | Exact line-pair matches for unparametrized edit/shell tests | — |
| SUGG-003 | Confirmed | 27 empty-buffer asserts in cited range | — |
| SUGG-004 | Partially Refuted | Duplication claim holds; "drift already" claim is false | `test/test_app.py:681` (`test_no_interactive_with_a_value_is_reported` exists) |
| SUGG-005 | Confirmed | 8 tests, exact setup repetition confirmed | — |
| SUGG-006 | Confirmed | 5 tests differ only by kwargs/substring | — |
| SUGG-007 | Confirmed | Contradicts project's own test-strategy.md | — |
| SUGG-008 | Confirmed | Third copy located at cited lines | — |
| SUGG-009 | Partially Refuted | Facts true; impact is purely hypothetical today | `yuio/io.py:5054-5055` (early return, no current caller passes `enable_bg_updates=True`) |
| SUGG-010 | Confirmed | isinstance-only vs. behavior-checking contrast confirmed | — |
| SUGG-011 | Confirmed | `ast.walk` over locals confirmed to overreach | — |
| SUGG-012 | Confirmed | Verified by mutation: line is dead code | — |
| SUGG-013 | Confirmed | Exact comment repeated 3x; mixed patch styles confirmed | — |
| SUGG-014 | Confirmed | 4 misplaced, newly-added tests confirmed | — |
| SUGG-015 | Confirmed | Confirmed, with added detail that it drops a read-only guard | — |
| SUGG-016 | Partially Refuted | No actual MRO conflict — each fixture has one provider | `test/test_io.py:1657-1717` (`_SeparateDestinations` defines neither `width` nor `ostream`) |
| SUGG-017 | Confirmed | New marker, corroborated by sibling class showing correct values | — |
| SUGG-018 | Confirmed | Identical `args` tuples duplicated across tables | — |
| SUGG-019 | Confirmed | No `ids=`, confirmed `ids=` used elsewhere in file | — |
| SUGG-020 | Refuted | Pre-existing from `f2156274`, months before this commit, untouched by it | `git blame test/conftest.py:1403-1407,1477,1680-1686` → `f2156274` |
| SUGG-021 | Confirmed | Contradicts CHANGELOG.md; commit touched this doc but missed D8 | — |
| SUGG-022 | Confirmed | New sentence-length names confirmed alongside pre-existing short names | — |
| SUGG-023 | Confirmed | Exact param/usage counts confirmed | — |

