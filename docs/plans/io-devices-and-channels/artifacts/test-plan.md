# Test Plan: IO devices and channels (commit f183b9b)

## Scope

Branch: `main`, commit `f183b9b` ("IO devices and channels"). Source files reviewed:
`yuio/io.py` (5295 lines), `yuio/term.py` (1365 lines), `yuio/app.py` (1713 lines),
`yuio/parse.py` (6619 lines, only the `_describe_choices` slice touched by this
commit). Test files reviewed: `test/test_io.py` (10345 lines, +5940 in this commit),
`test/test_term.py` (921 lines), `test/test_app.py` (1631 lines, +117), `test/test_parse.py`
(+4), `test/test_string.py`, `test/test_exec.py` (+16), `test/test_public_exports.py`
(+20), `test/conftest.py` (1744 lines, +223), root `conftest.py` (+47).

Also read as background, not as a source of truth: the team's own pre-implementation
`docs/plans/io-devices-and-channels/artifacts/test-strategy.md` (round-1, explicitly
marked "partly superseded") and `decision-log.md`, to identify what the team already
found and decided, and to avoid re-raising items they already resolved. Where the
shipped code disagrees with a still-"live" (non-superseded) decision-log entry, that
is called out below as a documentation-consistency note, not a test gap.

## Summary

The change ships a very large, deliberately planned test suite that already
implements almost every finding of the team's own pre-implementation test-strategy
review (destination/channel separation, the `--interactive` gate and its eight
skip-reason states, job-control stop/resume via a real pty-backed subprocess
harness, file-identity grouping via real `os.dup`'d file handles, D16 child-stream
pinning verified through minimal, non-over-specified `subprocess.run` argument
capture). Cross-checking the shipped tests against that document's own findings
(T1–T21, the BUG-A3 regression, `test_no_stale_exports`) found essentially all of
them realized, several with more rigor than requested (e.g. a full truth-table
parametrization of `interactive()`, a process-isolated purity check for the
"importing `yuio.io` alone touches nothing" contract). No untested or
partially-tested *committed* behavior of this change was found. The fixture
architecture (`setup_io`, `_install_io_state`, `_SeparateDestinations`) is sound,
was traced end-to-end with `pytest --setup-show`, and behaves as documented. The
only concrete, actionable findings are two duplication/quality items in
`test/test_app.py` and one stale-documentation note; both are Low priority.

| Priority | Count |
|----------|-------|
| High     | 0     |
| Medium   | 0     |
| Low      | 2     |
| Skipped  | 3     |

Full analysis written to: `/home/taminomara/p/yuio/docs/plans/io-devices-and-channels/artifacts/test-plan.md`

## Coverage Assessment

**Fixture wiring (`test/conftest.py`, `conftest.py`) — sound.**

- The autouse `setup_io` fixture (`test/conftest.py:290-369`) wires `yuio.term`'s
  module globals and builds one `_Output` bound to the shared `term`/`ostream`/
  `istream` legs, with an assertion block at both entry and exit
  (`test/conftest.py:302-323`, `363-369`) that fails loudly if a previous test
  leaked state — this is exactly the kind of guard that turns a silent
  cross-test-pollution bug into an immediate, attributable failure, and it is
  proportionate to how much global module state (`yuio.term._TTY_OSTREAM`,
  `_COLOR_SUPPORT`, `_EXPLICIT_INTERACTIVE`, `yuio.io._PROMPT_STATE`, `_OUTPUT`,
  `_STDERR_CHANNEL`, `_STDOUT_CHANNEL`, ...) this feature introduces.
- `_install_io_state` (`test/conftest.py:253-287`) is the single construction
  point both `setup_io` and every `_SeparateDestinations`-derived class reuse; it
  is not duplicated per test class.
- `_SeparateDestinations` (`test/test_io.py:1657-1719`) is the "three legs" fixture
  the team's own test-strategy document concluded was necessary after an earlier
  design (repointing `yuio.term._TTY_OUTPUT` via `monkeypatch` under the shared
  `setup_io`) proved unworkable (documented at
  `docs/plans/io-devices-and-channels/artifacts/test-strategy.md:45-51`). I traced
  its actual fixture-teardown order with
  `pytest --setup-show test/test_io.py::TestSeparateDestinations::test_message_goes_to_the_default_channels_destination`
  and confirmed it is correct: `setup_io` builds one `_Output` bound to
  `term`/`ostream`/`istream` (never exercised by these tests beyond being asserted
  empty), `setup_io_separate` (`test/test_io.py:1698-1719`) then builds a second
  one bound to `default_term`/`default_ostream`/`default_istream` via the same
  `monkeypatch`, and both are torn down independently through their own captured
  `_Output` reference — `monkeypatch`'s own undo (which restores `yuio.io._OUTPUT`
  et al. to `None`) runs last, after both. The convention (`term`/`ostream`/
  `istream` always mean "the terminal"; a `default_`-prefixed leg exists only in
  classes that need to distinguish the default channel's destination from the
  terminal) is applied consistently everywhere I sampled it
  (`TestSeparateDestinations`, `TestForcedInteractiveDestination`,
  `TestSkippedQuestionReport`, `_BackgroundedPrompt`,
  `TestChildProcessOnASeparateDestination`). Building two full `_Output` instances
  per test in every `_SeparateDestinations`-derived class is a real cost (dozens of
  test classes pay it), but it is a documented, reasoned trade-off, not an
  oversight, and every sampled test asserts against buffer/file content rather
  than fixture internals.
- `merged_ostreams` (`test/conftest.py:129-137`) and the `_SeparateDestinations`
  `default_device`/`term_device` real-file-descriptor fixtures
  (`test/conftest.py:100-106`, `test/test_io.py:1661-1665`) correctly use a real
  temp file rather than a pipe or a mocked `fileno()`, matching the documented
  reason ("Windows zeroes a pipe's device and inode") and giving `_same_device`
  something genuine to compare — this is the load-bearing real-OS-object
  infrastructure the file-identity behavior (D6 second stage) needs, and it is
  exercised both directly (`test_term.py:TestSameDevice`,
  `test_io.py:TestWhichChannelsReachTheTaskTerminal.test_a_standard_output_stream_on_the_task_terminal_is_sequenced`)
  and through a real subprocess with real shell-style redirection
  (`test_io.py:2746-2768`, `_run_with_merged_streams`).
- `IOMocker`/`WidgetChecker` (`test/conftest.py:767-1243`) are unchanged in kind by
  this commit and were not the focus of this review; they were used, not
  re-audited, as the existing convention for widget-driven `ask()`/task tests.
- `_run_as_a_job` (`test/test_io.py:5499-...`) and the `_JOB_CONTROL_SHELL` snippet
  it drives are a real subprocess/pty harness (session leadership, process groups,
  `SIGTTOU`, `tcsetpgrp`) rather than a mock of `_is_foreground`/`_pause` — this
  matches the team's own conclusion that job-control semantics cannot be faithfully
  mocked, and it is scoped narrowly to the tests that actually need real process-group
  behavior (`TestPromptsUnderJobControl`, `TestStoppingRequiresRecoverability`,
  `TestStoppingLooksPastTheImmediateParent`, `TestJobControlHarnessIsolation`,
  `TestJobControlHarnessReach`, `TestAChildAcrossTwoTerminals`); everywhere else
  (`_BackgroundedPrompt` and friends) uses an in-process mock of `_pause`/
  `_may_stop_on`, which is proportionate since those tests are about *what gets
  written before the stop*, not the stop mechanism itself.
- `assert_types` (`conftest.py:514-578`, root) type-checks snippets against three
  real type checkers with exact `(line, rule)` diagnostics rather than a loose
  "any error" check, and is used for the genuinely checker-sensitive `ask[...]`
  inference surface (`TestAskTyping`, `TestModuleChannelTyping`) — proportionate to
  what it tests, not used elsewhere as a substitute for runtime behavioral tests.

**Test quality — behavioral, not implementation-coupled, in every class sampled.**
I read in full or in detail: `TestSetup`, `TestSeparateDestinations`,
`TestForcedInteractiveDestination`, `TestAChannelWritesToItsOwnDestination`,
`TestSkippedQuestionReport`, `TestTheSkipReportUnderASuspension`,
`TestWhichConditionTheReportNames`, `TestWhichChannelsReachTheTaskTerminal`,
`TestHeadings`, `TestColorOnDestinations`, `TestInteractive`,
`TestPlainPromptChoices`, `TestChildProcessStreams`,
`TestChildProcessOnASeparateDestination`, `TestSuspendOutput`,
`_BackgroundedPrompt` and its four subclasses, the job-control classes, and
`TestColorFlag`/`TestInteractiveFlag` in `test_app.py`. Every assertion I read
checks an observable outcome: buffer/file contents, a raised exception and its
message, a returned value, or (in exactly the two places it is appropriate —
`subprocess.run` for D16 child-stream pinning, `TestChildProcessStreams` at
`test/test_io.py:6501-6520` and `TestChildProcessOnASeparateDestination` at
`test/test_io.py:6566-6585`) the three specific keyword arguments (`stdin`,
`stdout`, `stderr`) a mocked `subprocess.run` received, read via `.get(...)` rather
than asserting the full call signature — exactly the discipline needed to avoid
over-specification, and it matches what the team's own test-strategy document
recommended for this exact case
(`test-strategy.md:267`, "Low risk if the assertion checks only the three
stream-fd keyword arguments... Do not attempt to verify this via captured
content"). I found no test that asserts a mock's call count or argument list
with no behavioral outcome also verified, and no assertion coupled to a private
attribute name where a public one would do.

**Coverage of the interactivity/channel model is complete against the code's own
branches.** `_detect_prompt_state` (`yuio/io.py:1600-1618`) has eight states;
I found or confirmed a test exercising the skip-report or ask-behavior for all
eight: `OK`/`FORCED` (implicit throughout `TestAsk*`, explicit in
`TestForcedInteractiveDestination`), `DISABLED`
(`test_io.py:2294`), `NO_CONSOLE` (`test_io.py:2425`), `IN_CI`
(`test_io.py:2281`), `INPUT_NOT_A_TERMINAL` (the default fixture state of most
`_SeparateDestinations` classes), `OUTPUT_NOT_A_TERMINAL` and `SPLIT_DEVICE`
(parametrized together at `test_io.py:2217-2235`, and separately at
`test_io.py:2464` and `2477`). `interactive()` itself
(`yuio/io.py:1965-1984`) has a full five-condition truth table at
`test_io.py:3201-3240` plus process-isolation and memoization checks
(`test_io.py:3280-3310`).

## Findings

**T1: `test/test_app.py`'s `TestColorFlag` and `TestInteractiveFlag` are structurally
duplicated and could collapse via parametrization**
- **Priority:** Low
- **Test level:** Unit (quality/duplication, not a coverage gap)
- **Entry point:** `test/test_app.py:585-700` (both classes, added whole in this
  commit; source counterpart `yuio/app.py:_PreScannedOption` and its two
  subclasses `_ColorOption`/`_InteractiveOption`, added at
  `yuio/app.py:1568` onward per `git show f183b9b -- yuio/app.py`)
- **Gap type:** Quality — not untested, both classes pass; the issue is
  maintenance cost from duplication, not missing behavior.
- **Test approach:**
  - **Behavior:** five of the six tests in each class — `test_recognized_flags_are_pinned`,
    `test_following_token_is_not_consumed_as_a_value`,
    `test_no_{color,interactive}_with_a_value_is_reported`, and
    `test_abbreviated_flag_is_reported` — assert identical mechanics
    (`_PreScannedOption`'s shared `process`/flag-matching logic) against the two
    option subclasses, differing only in flag names and error-message
    substrings. Only `test_unrecognized_value_is_reported` and the
    accepted-spelling test genuinely differ (different valid-value sets per
    option).
  - **Remediation:** parametrize the five mechanical tests over
    `(option_flag, negative_flag)` (or over the option class itself, since
    `_ColorOption`/`_InteractiveOption` are real, named subclasses in source) in
    one class, keeping the two option-specific value tests
    (`test_unrecognized_value_is_reported`/accepted-spelling) separate since
    they encode genuinely different data (color spellings vs.
    `yuio.term._INTERACTIVE_SETTINGS`).
- **Brittleness assessment:** Not brittle as written today — this is a
  maintenance/readability recommendation, not a correctness risk. Low priority
  because the current duplication is small (two ~40-line classes) and each test
  reads clearly on its own; I would not block on this, only flag it as an easy
  win the next time either class is touched.
- **Discriminating power:** Not applicable — this is a refactor recommendation,
  not a new-test recommendation; no code change is being newly caught.

**T2: `decision-log.md`'s D8 ("heading gets a blank line above it, scoped to the
destination") is stale relative to the shipped, well-tested behavior — a
documentation note, not a test gap**
- **Priority:** Low (informational)
- **Entry point:** `yuio/io.py` (no blank-line-insertion code exists;
  confirmed by `grep -n separat yuio/io.py` returning nothing relevant) vs.
  `docs/plans/io-devices-and-channels/artifacts/decision-log.md:116-129` (D8,
  not marked "Superseded", unlike neighboring D9/D10) vs.
  `CHANGELOG.md:151-155` ("`yuio.theme.Theme.separate_headings` is gone...
  `yuio.io.raw` / `yuio.io.MessageChannelBase.raw` no longer take `heading=`. A
  heading is printed with no blank line before or after it").
- **What I checked:** `test/test_io.py:2717-2743` (`TestHeadings`, 3 tests) all
  assert the exact rendered output contains **no** blank line, whether the
  heading is first, follows a message, or follows another heading — this
  directly contradicts D8's stated decision ("a heading separates from prior
  output only when something was already written to that same destination")
  but matches the CHANGELOG's breaking-change note for this same commit. The
  round-1 `test-strategy.md`'s High-priority findings T1/T2/T14 (per-destination
  heading-separation state, and its cross-terminal/cross-buffer variants) are
  therefore inapplicable: there is no blank-line-insertion behavior left in the
  shipped code to test, and `TestHeadings`'s three tests correctly and
  completely pin the "never a blank line" contract that actually shipped.
- **Why this is not a test-plan finding:** there is no missing test — the
  behavior these old findings targeted was deliberately removed in this same
  commit, and the tests that exist correctly assert its absence. I record this
  only so the deferral of T1/T2/T14 below is traceable to evidence rather than
  to "the old document says so."
- **Recommendation:** outside this review's scope (test coverage, not planning
  docs), but worth a one-line fix to `decision-log.md` marking D8 superseded by
  the `separate_headings` removal, for the same reason the team already marked
  D9/D10/D16-adjacent entries superseded elsewhere in that file.

## Deferred / Skipped Tests

**S1: Per-destination heading-separation tests (T1/T2/T14 from the round-1
test-strategy document)**
- **Entry point:** would-be entry point in `yuio/io.py`'s emit path; see T2
  above for the evidence trail.
- **Reason:** the behavior these tests would target does not exist in the
  shipped code. `TestHeadings` (`test/test_io.py:2717-2743`) already asserts
  the behavior that did ship (no blank line, ever), which is the correct,
  complete test for the actual contract.
- **Discriminating power:** not determined for the withdrawn behavior itself
  (there is nothing to catch a regression *toward* per-destination spacing,
  because that was never shipped); for the contract that did ship,
  `TestHeadings`'s three tests already catch a regression that reintroduces a
  blank line in any of the three sampled orderings (first heading, after a
  message, after another heading).

**S2: A unit test asserting `yuio.io.raw`/`MessageChannelBase.raw` reject a
`heading=` keyword**
- **Entry point:** `yuio/io.py:2844-2854` (`MessageChannelBase.raw`'s current
  signature, which has no `heading` parameter)
- **Reason:** passing `heading=` to a function whose signature does not declare
  it raises Python's own `TypeError` with no custom validation logic behind it
  — unlike the five formatting keywords and three destination keywords that
  *are* tested this way (`test/test_io.py:1638-1655`,
  `MESSAGE_CALLS`/`_a_formatting_keyword_on_a_message_raises`), there is no
  yuio-authored branch here to protect. Writing a test for interpreter-enforced
  signature mismatches is coverage-metric chasing against code with no
  behavioral commitment to verify.
- **Discriminating power:** none found — no plausible implementation change
  under this library's control could silently make `raw(heading=True)` stop
  raising without also changing the (already-tested) five/three-keyword
  rejection tests' own mechanism, since they share the same "reject unknown
  keyword" pattern at the call sites that do validate.

**S3: A dedicated test for `_MockedOStream.fileno()`'s current (fixed) behavior**
- **Entry point:** `test/conftest.py:1340-1353`
- **Reason:** the team's own test-strategy document flagged the pre-fix version
  (a hard-coded `fileno() -> 1`) as a prerequisite defect
  (`test-strategy.md:52`). I confirmed the shipped fixture now raises
  `io.UnsupportedOperation` via `io.StringIO.fileno()`'s default behavior unless
  an explicit `device=` is supplied, which is exactly the fix recommended. This
  is test-infrastructure code, not production code; its correctness is proven
  by every test elsewhere in the suite that relies on device-identity
  comparisons (`TestSameDevice`, `TestWhichChannelsReachTheTaskTerminal`,
  `TestWhichConditionTheReportNames`) already exercising it and passing. A
  standalone unit test of the fixture itself would test test-infrastructure in
  isolation from any behavior it exists to support — recommend only if this
  fixture's contract changes again without a corresponding behavioral test
  catching the regression.
- **Discriminating power:** none found independently of the tests already
  listed above that depend on it.

## Coverage Estimate

No new tests are recommended as required. The change's committed behaviors —
per-destination write isolation, the standard-stream channels, the eight-state
interactivity gate and its skip report, job-control stop/resume, file-identity
grouping, forced-color/theme/unicode composition on non-terminal destinations,
D16 child-stream pinning for both `edit` and `shell`, and the `--interactive`/
`--no-interactive` CLI flag — all have direct, behavioral test coverage today,
much of it exceeding the rigor the team's own pre-implementation review called
for. The two Low-priority items (T1 test-app.py duplication, T2 documentation
note) are maintenance/hygiene items, not coverage gaps, and neither blocks
merge on coverage grounds. Residual risk is concentrated in exact wording of
user-facing skip-report text (already deliberately tested by substring rather
than full-text snapshot, per `TestSkippedQuestionReport`) and in areas outside
this review's scope (pre-existing `Task`/`iter_time`/`wait` machinery in
`test_io.py`, which this commit did not materially change).
