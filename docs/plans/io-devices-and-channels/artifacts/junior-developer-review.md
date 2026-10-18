# Junior-Developer Review: tests added by "IO devices and channels" (f183b9b)

## Scope

Branch `main`, commit `f183b9b` ("IO devices and channels"). Reviewed the test-side files on the
scoped list:

- `/home/taminomara/p/yuio/test/test_io.py` (+5940 / −123)
- `/home/taminomara/p/yuio/test/test_term.py` (+526 / −604)
- `/home/taminomara/p/yuio/test/conftest.py` (+180 / −43)
- `/home/taminomara/p/yuio/conftest.py` (+35 / −12)
- `/home/taminomara/p/yuio/test/test_string.py` (+~470)
- `/home/taminomara/p/yuio/test/test_app.py` (+117)
- `/home/taminomara/p/yuio/test/test_conftest.py` (new, 62 lines)
- `/home/taminomara/p/yuio/test/test_exec.py` (+16 / −5)
- `/home/taminomara/p/yuio/test/test_widget.py` (+22)
- `/home/taminomara/p/yuio/test/test_public_exports.py` (+20 / −6)
- `/home/taminomara/p/yuio/test/test_parse.py` (+4)

Read outward for context only (no findings raised against them): `yuio/io.py`, `yuio/term.py`,
`yuio/theme.py`, `yuio/widget.py`, `yuio/app.py`, `CLAUDE.md`, `CONTRIBUTING.md`,
`docs/plans/io-devices-and-channels/artifacts/test-strategy.md`.

Verification performed: ran `test/test_io.py`, `test/test_term.py`, `test/test_conftest.py`
(819 passed, 9 skipped, ~5 s); ran three mutation probes on working copies that were reverted
afterwards (see JD-001, JD-008). Git was available; no ADRs are tracked (`CLAUDE.md`, "Project
Discovery"), so Protocol 4 ran against `CLAUDE.md` comment etiquette plus same-repo precedent.

## Plain-Language Restatement

The library used to have one place that output went; now every message names its own destination,
and only messages that land on the same terminal the progress bars are drawn on have to take turns
with the drawing. Whether anyone is actually watching is decided once when the program starts, from
stdin and stderr, and `--interactive` can override it. The tests that come with this build a fake
world for each case: a fake terminal (one temp-file descriptor shared by a fake in-stream and a fake
out-stream), fake standard streams, and a fake `_Output` object, all wired in by an always-on
fixture in `test/conftest.py`. Tests that need a *different* world — a second terminal, a file
instead of a terminal, a backgrounded process, a real pty — rebuild that wiring on top of the
always-on one, in six different ways.

Writing that last sentence was hard, and that is itself the main signal in this review: the
production idea is clean, the test wiring around it is not.

## Question Log

### Who and Why

- **Q1 [Answered]:** Who reads these tests next? — A maintainer changing `yuio/io.py` or
  `yuio/term.py`; there is no separate integration suite
  (`CLAUDE.md`, "Layout": `test/` — pytest suite, `test_*.py` per module).
- **Q2 [Answered]:** Why now? — The output layer was reworked in the same commit; the tests are the
  change's safety net (commit message, f183b9b).
- **Q3 [Answered]:** Has the team already decided the shape of this test wiring? — Yes, partly.
  `docs/plans/io-devices-and-channels/artifacts/test-strategy.md` decided: keep the autouse
  `setup_io` default wiring; add a separate pair for the default channel where a test needs three
  legs; `merged_ostreams` (real files) is the only way to test device grouping; no pty except
  job-control tests; skip-report assertions use substrings. Findings below stay off those decisions
  and target the mechanics instead.

### What and Scope

- **Q4 [Answered]:** What is under test? — Channel/destination routing, interactivity detection,
  the skipped-question report, stream take-over, job-control behaviour, and (in `test_string.py`)
  the new capability-free `str()` rendering.
- **Q5 [Open → OQ1]:** Is `_DEFERRED_APPEARANCE` (`test/test_string.py:26`) a deferral with a
  reopen trigger, or a permanent behaviour change whose 28 stale expectations should be deleted?
- **Q6 [Answered]:** How many distinct ways does `test_io.py` install io state? — Six:
  `_install_io_state` called directly (12 test bodies), `destination` (`test_io.py:1102`),
  `setup_io_separate` (`1697`), `make_destination` (`2535`), `rebuild_default_destination`
  (`3030`), `make_default_destination` (`9161`). See JD-004.

### Assumptions and Evidence

- **Q7 [Answered]:** Does the `width` fixture override actually control report wrapping in the
  skip-report classes? — No. Verified by probe: setting it to `12` leaves all 21 tests in
  `TestSkippedQuestionReport` / `TestWhichConditionTheReportNames` green. See JD-001.
- **Q8 [Answered]:** Does `monkeypatch.setattr(RenderContext, "_override_wh", None)` in
  `test_widget.py:597` do anything? — No. Verified by probe: deleting it leaves the test green;
  the class default is already `None` (`yuio/widget.py:481`). See JD-008.
- **Q9 [Answered]:** Does `test_recognized_flags_are_pinned` actually pin the app flags against
  `yuio.term`'s argv scan? — No; it compares against a literal declared four lines above it in the
  same file. See JD-007.
- **Q10 [Assumed]:** `_MockedOStream.isatty()` returning `True` while `os.isatty(fileno())` is
  `False` for the same object is safe. Assumption: production code only ever calls
  `stream.isatty()`. True today (`yuio/term.py:1023`, `yuio/term.py:1057` are the only call sites).
  If that changes, the whole mocked-terminal premise silently inverts. See JD-012.
- **Q11 [Answered]:** Do the un-stopped `_Output` objects leak threads? — No, while
  `enable_bg_updates=False`: the thread and the `atexit` hook are created in `_ensure_bg_updates`
  (`yuio/io.py:5054-5071`), which returns immediately when the flag is off. See JD-005.
- **Q12 [Open → OQ2]:** Are the four `setup_io` overrides in `test_term.py` deliberate opt-outs of
  the conftest wiring, or accidental name collisions? See JD-002.

### Prior Art, Specialist Domains, Done and Exit

- **Q13 [Answered]:** Any coding standard on tests? — None. `CONTRIBUTING.md` covers setup and task
  running only; `CLAUDE.md` covers comment etiquette, which applies. No ADRs tracked.
- **Q14 [Answered]:** Which parts touch specialist ground? — Job-control/pty harness (process and
  signal behaviour), the `_Output` locking/thread tests, and the test-suite design itself. Handoffs
  in the summary.
- **Q15 [Answered]:** Is the suite fast? — Yes: 819 tests in ~5 s. No performance finding.

## Assumptions

- The team's `test-strategy.md` decisions (autouse `setup_io` default wiring, separate default-channel
  leg, real-file `merged_ostreams`, pty only for job control, substring skip-report assertions) are
  settled; findings do not re-litigate them.
- Deferred items named in the branch context (two physical terminals as separate destinations,
  per-channel color overrides, value-aware CI detection) are out of scope.
- Everything in the diff is new test code unless noted; `git show f183b9b -- test/test_io.py`
  is +5819 / −123, so pre-existing tests (`test_info`, `test_warning`, the `TestTask` screens) are
  untouched and out of scope.
- The review is an assessment only; no fixes were applied and the three mutation probes were
  reverted with `git checkout`.

## Open Questions

**OQ1: Is `_DEFERRED_APPEARANCE` a deferral or a permanent behaviour change?**

- **Why it matters:** 28 strict-xfail parameters assert values that the team believes are wrong.
  If permanent, they are dead weight that will confuse the next reader; if deferred, there is no
  trigger recorded for reopening them.
- **Findings affected:** JD-014
- **How to resolve:** the change author; a one-line note either way.

**OQ2: Are the `setup_io` overrides in `test_term.py` a deliberate opt-out idiom?**

- **Why it matters:** If deliberate, the idiom needs a name that says so and a comment; if
  accidental, two of the four classes are running without any of the suite's io isolation for no
  reason.
- **Findings affected:** JD-002
- **How to resolve:** the change author.

**OQ3: Should `_install_io_state` become the single supported entry point, with one fixture?**

- **Why it matters:** Six wiring mechanisms is the single largest readability cost in the new tests.
  Consolidating is cheap now and expensive later.
- **Findings affected:** JD-003, JD-004, JD-005, Y3
- **How to resolve:** the change author; `test-strategy.md` does not cover this level of mechanics.

## Summary

Reviewed the ~9,500 lines of tests added by f183b9b across 11 files. The tests are behaviourally
solid — they pass, they run in about five seconds, and they cover the routing, interactivity and
job-control stories the change introduces — but the fixture wiring is muddied in places: six
overlapping ways to install io state, five verbatim copies of one teardown fixture, four silent
overrides of the suite's autouse `setup_io`, and three fixture overrides plus one monkeypatch that
are verifiably inert.

| Severity          | Count |
|-------------------|-------|
| Blocks decision   | 0     |
| Muddies artifact  | 4     |
| Worth clarifying  | 9     |
| Polish            | 2     |

Open Questions: 3
Specialist handoffs: 3
YAGNI candidates (advisory, separate from severity): 6

Full review written to: `/home/taminomara/p/yuio/docs/plans/io-devices-and-channels/artifacts/junior-developer-review.md`

## Findings

**JD-001: A `width` fixture override and its comment claim a causal link that does not exist**

- **Protocol:** Hidden-Assumption Audit
- **Location:** `test/test_io.py:2136-2139` (`TestSkippedQuestionReport.width`),
  `test/test_io.py:2410-2413` (`TestWhichConditionTheReportNames.width`)
- **Evidence:**
  ```python
  @pytest.fixture
  def width(self) -> int:
      # Wide enough that a report doesn't wrap.
      return 200
  ```
  In both classes `default_term` is built without `ostream_is_tty`
  (`test/test_io.py:2147-2151`, `test/test_io.py:2415-2419`:
  `yuio.term.Term(default_ostream, default_istream, is_unicode=True)`). `yuio/io.py:760-762` only
  calls `get_tty_size` when `term.ostream_is_tty or term.supports_colors`; otherwise the width is
  `Theme.fallback_width`, which is `80` (`yuio/theme.py:806`). The `width` fixture is consumed only
  by `setup_io`'s `get_tty_size` patch (`test/conftest.py:327-330`), which is never reached here.
- **What the artifact assumes:** that overriding `width` widens the default channel. It does not:
  the reports in these classes wrap at 80 regardless. The sibling class
  `TestTheSkipReportUnderASuspension` (`test/test_io.py:2342-2345`) carries the *same* comment and
  there it is correct, because its `default_term` sets `ostream_is_tty=True`
  (`test/test_io.py:2356-2358`).
- **Verified:** replacing `return 200` with `return 12` in each class and re-running leaves all
  14 + 7 tests green. Confirming this, `test_a_gate_shut_by_a_detected_ci_run_names_it_and_wraps_saying_so`
  (`test/test_io.py:2276-2288`) sits inside the width-200 class and asserts a hard wrap at 80, with
  the comment "The CI scaffolding is 77 characters wide, so the report wraps at 80."
- **Why this matters (in plain terms):** two classes carry a knob that does nothing and a comment
  that says why it is there. The next person who needs a narrower report will turn the knob, see no
  change, and lose an hour. The same comment being right one class down makes it worse, not better.
- **Related questions:** Q7 (answered)
- **Standard or precedent:** `CLAUDE.md`, "Comment etiquette" rule 3 — "Comments must describe
  current state of code."
- **Specialist to consult:** N/A
- **Severity:** Muddies artifact
- **Suggested next step:** drop both `width` overrides and their comments, or note that the width
  comes from `Theme.fallback_width` for a non-tty destination.

---

**JD-002: Four classes in `test_term.py` silently switch off the suite's io isolation by shadowing `setup_io`**

- **Protocol:** Standards & Conventions Conflict
- **Location:** `test/test_term.py:444-450` (`TestFindTty`), `621-627`
  (`TestColorSupportFromStream`), `791-795` (`TestInterrogationFailure`), `851-855` (`TestTtySize`)
- **Evidence:**
  ```python
  class TestTtySize:
      @pytest.fixture(autouse=True)
      def setup_io(self):
          yield

          _reset_terminal_resolution()
  ```
  `test/conftest.py:290-369` defines an autouse fixture also named `setup_io` that installs the
  mocked terminal, `_Output`, both built-in channels, `_PROMPT_STATE`, the `sys.argv` and
  `get_tty_size` patches, and the fifteen "previous test didn't clean up" assertions. A same-named
  fixture in a class overrides it entirely.
- **What the artifact does:** turns all of that off for those classes. `TestInterrogationFailure`
  and `TestTtySize` have fixture bodies whose *only* net effect is the override — they add a bare
  `yield` and a teardown that `_reset_terminal_resolution()` already covers.
- **Why this matters (in plain terms):** nothing in the name, the signature, or a comment says
  "this class runs without the suite's io isolation." A reader sees a fixture called `setup_io` and
  reads it as extra setup. The consequence is visible one screen away:
  `test/test_term.py:634-635` carries "Otherwise `get_term_from_stream` opens the real controlling
  terminal" and hand-patches `_TTY_SETUP_PERFORMED`, which is exactly the protection the conftest
  fixture would have provided. Three of the four classes are new in this commit.
- **Related questions:** Q12 (open — OQ2; if the override is deliberate, this drops to a naming and
  comment finding rather than a wiring one)
- **Standard or precedent:** same-repo precedent — every other class in the suite inherits the
  conftest `setup_io`; `test/conftest.py:302-323` is the project's own statement that this isolation
  matters.
- **Specialist to consult:** N/A
- **Severity:** Muddies artifact
- **Suggested next step:** answer OQ2; if deliberate, rename to something like
  `no_shared_io_setup` and add a one-line comment; if not, delete the two no-op overrides.
- Unverified: could not inspect the author's intent behind the name reuse, because the commit
  message and `test-strategy.md` are silent on it.

---

**JD-003: Five verbatim copies of the same eight-line `setup_io_fresh` fixture**

- **Protocol:** Clarifying-Question Sweep (duplication)
- **Location:** `test/test_io.py:48-58`, `387-397`, `838-848`, `887-897`, `2849-2859`; a sixth
  variant at `2907-2912`
- **Evidence:**
  ```python
  @pytest.fixture(autouse=True)
  def setup_io_fresh(self, monkeypatch: pytest.MonkeyPatch):
      monkeypatch.setattr("yuio.io._OUTPUT", None)
      monkeypatch.setattr("yuio.io._STDERR_CHANNEL", None)
      monkeypatch.setattr("yuio.io._STDOUT_CHANNEL", None)

      yield

      yuio.io.restore_streams()
      if yuio.io._OUTPUT is not None:
          yuio.io._OUTPUT.stop()
  ```
  Identical in all five places. The teardown half is separately duplicated a seventh time as the
  `restore_wrapped_streams` fixture (`test/test_io.py:2708-2714`).
- **What the artifact leaves unclear:** whether the copies are meant to stay in step. If a future
  global joins the trio (the commit itself added `_STDOUT_CHANNEL` and `_STDERR_CHANNEL` where there
  used to be one `_IO_MANAGER`), five sites have to change together and nothing enforces it.
- **Why this matters (in plain terms):** this is the fixture that decides whether a test starts from
  a cold output layer. Five hand-maintained copies of that decision is how you end up with four of
  them right and one subtly stale.
- **Related questions:** Q6 (answered), OQ3
- **Standard or precedent:** same-repo precedent — `test/conftest.py` already hosts shared fixtures.
- **Specialist to consult:** N/A
- **Severity:** Worth clarifying
- **Suggested next step:** move one copy to `test/conftest.py` as a non-autouse fixture and request
  it from the six classes.

---

**JD-004: Six overlapping ways to install io state, two of them functionally identical**

- **Protocol:** Clarifying-Question Sweep (architecture of the wiring)
- **Location:**
  - direct `_install_io_state(...)` in test bodies: `test/test_io.py:2576, 2594, 2613, 2641, 2672,
    2694, 3014, 3043, 8214, 8318, 8345` (11 sites)
  - `destination` fixture: `test/test_io.py:1102-1122`
  - `_SeparateDestinations.setup_io_separate`: `test/test_io.py:1697-1718`
  - `make_destination` + `MakeDestination` Protocol: `test/test_io.py:2524-2559`
  - `rebuild_default_destination`: `test/test_io.py:3030-3056`
  - `make_default_destination` + `MakeDefaultDestination` Protocol: `test/test_io.py:9150-9178`
- **Evidence:** `make_destination` and `rebuild_default_destination` differ only in argument order
  and whether they return the `_Output`:
  ```python
  # 2548
  destination = _install_io_state(monkeypatch, term, theme, stdout=stdout, stderr=stderr,
                                  enable_bg_updates=enable_bg_updates)
  built.append(destination); return destination
  # 3043
  destinations.append(_install_io_state(monkeypatch, term, theme, stdout=stdout, stderr=stderr,
                                        enable_bg_updates=enable_bg_updates))
  ```
  `make_default_destination` (`9161-9178`) is a third layer that calls `make_destination` that calls
  `_install_io_state`.
- **What the artifact leaves unclear:** which mechanism a new test should use.
  `TestWhichChannelsReachTheTaskTerminal` (`2565-2706`) repeats the same eight-line
  `_install_io_state(...)` block six times in six test bodies, while the `make_destination` fixture
  that would collapse it sits 40 lines above and is used only in three tests, 6000 lines later.
- **Why this matters (in plain terms):** if I am adding a test tomorrow I have to read six
  mechanisms to pick one, and whichever I pick, someone reviewing it has to check which of the six
  I used and whether it stops the `_Output` it built.
- **Related questions:** Q6 (answered), OQ3
- **Standard or precedent:** N/A (no test-authoring standard exists; this finding is itself a
  Protocol 4 note that the repo has no such standard)
- **Specialist to consult:** N/A
- **Severity:** Muddies artifact
- **Suggested next step:** answer OQ3; pick one fixture, move it to `test/conftest.py`, and use it
  from all six sites.

---

**JD-005: `_Output` objects built inside test bodies are never stopped, while three fixtures carefully stop theirs**

- **Protocol:** Scope & Definition-of-Done
- **Location:** un-stopped: `test/test_io.py:2576, 2594, 2613, 2641, 2672, 2694, 3014, 3043 (via
  fixture — stopped), 8214, 8318, 8345`; stopped: `test/test_io.py:1122` (`destination.stop()`),
  `1718` (`destination.stop()`), `2558-2559` (`for destination in built: destination.stop()`)
- **Evidence:**
  ```python
  # test/test_io.py:2641 — return value discarded, never stopped
  _install_io_state(
      monkeypatch, task_term, None, stdout=out, stderr=err, enable_bg_updates=False,
  )
  ```
  versus `test/test_io.py:2556-2559`:
  ```python
  yield make
  for destination in built:
      destination.stop()
  ```
- **What the artifact assumes:** that an `_Output` built with `enable_bg_updates=False` needs no
  teardown. That is true today — `yuio/io.py:5054-5056` returns before creating the thread or
  registering `atexit` when the flag is off — but `_Output.stop()` also flushes lines held by an
  unresumed suspension (`yuio/io.py:5002-5011`), so an un-stopped one silently drops them.
- **Why this matters (in plain terms):** the codebase is telling two stories about the same object.
  Three fixtures say "you must stop this"; eleven test bodies say "you needn't." The day someone
  passes `enable_bg_updates=True` in one of those eleven places, they inherit a leaked daemon thread
  and an `atexit` hook, and nothing in the surrounding code warns them.
- **Related questions:** Q11 (answered), OQ3
- **Standard or precedent:** same-repo precedent — the three fixtures above.
- **Specialist to consult:** N/A
- **Severity:** Worth clarifying
- **Suggested next step:** route the eleven direct calls through a fixture that owns the lifetime
  (resolves alongside JD-004).

---

**JD-006: `TestColorFlag` and `TestInteractiveFlag` are near-identical class bodies**

- **Protocol:** Clarifying-Question Sweep (duplication / parametrization)
- **Location:** `test/test_app.py:589-639` and `test/test_app.py:646-698`
- **Evidence:** both classes contain, in the same order, `test_unrecognized_value_is_reported`,
  an accepted-spellings parametrize, `test_recognized_flags_are_pinned`,
  `test_following_token_is_not_consumed_as_a_value`, `test_no_*_with_a_value_is_reported`,
  `test_abbreviated_flag_is_reported`, with identical bodies up to the flag string. For example
  `test/test_app.py:611-619` and `test/test_app.py:670-678` differ only in `--color` vs
  `--interactive`.
- **What the artifact leaves unclear:** whether the two flags are meant to behave identically. They
  are (both go through the same `yuio.app` option machinery and the same
  `yuio.term._detect_explicit_*_settings` shape), which is precisely the invariant a shared
  parametrized suite would state once and enforce for both.
- **Why this matters (in plain terms):** if a third such flag is added, this becomes three copies.
  And today, a fix applied to one class and not the other passes CI.
- **Related questions:** Q4 (answered)
- **Standard or precedent:** same-repo precedent — `test/test_io.py` uses class-level
  `@pytest.mark.parametrize` for exactly this shape (e.g. `test/test_io.py:5282-5283`,
  `6485-6486`).
- **Specialist to consult:** N/A
- **Severity:** Worth clarifying
- **Suggested next step:** parametrize one class over
  `(flag, option_class, expected_flags, accepted_values, rejected_values)`.

---

**JD-007: `test_recognized_flags_are_pinned` does not pin what its comment says it pins**

- **Protocol:** Evidence-and-Reasoning Check
- **Location:** `test/test_app.py:585-586` and `609-610`; `test/test_app.py:642-643` and `668-669`
- **Evidence:**
  ```python
  # `yuio.term` scans `sys.argv` for these before parsing; `_ColorOption` must match.
  COLOR_FLAGS = ["--color", "--no-color"]
  ...
  def test_recognized_flags_are_pinned(self):
      assert yuio.app._ColorOption().flags == COLOR_FLAGS
  ```
  The scan the comment refers to lives at `yuio/term.py:953-955` (`elif arg in ("--color",
  "--force-color")` / `("--no-color", "--force-no-color")`) and `yuio/term.py:988-992`
  (`--interactive` / `--no-interactive`). There is no shared constant; the test compares the app
  option against a literal declared 24 lines above it in the same test file.
- **What the artifact claims:** that the test keeps `yuio.app`'s flags in step with `yuio.term`'s
  argv scan. It does not — it keeps them in step with a hand-copied list. Rename the literals in
  `yuio/term.py` and both tests stay green.
- **Why this matters (in plain terms):** this is a test whose whole reason for existing is stated in
  its comment, and the comment is the part that isn't tested. The sibling test one line down does it
  right: `test_every_scanned_spelling_is_accepted` (`test/test_app.py:661-667`) parametrizes over
  `yuio.term._INTERACTIVE_SETTINGS`, the real source.
- **Related questions:** Q9 (answered)
- **Standard or precedent:** same-file precedent — `test/test_app.py:661`.
- **Specialist to consult:** N/A
- **Severity:** Muddies artifact
- **Suggested next step:** hoist the flag names into a constant in `yuio/term.py`, have both the
  scan and the test read it — or, minimally, correct the comment to say what the test actually does.

---

**JD-008: A no-op `monkeypatch` line with a comment attributing it to a fixture that does not do that**

- **Protocol:** Standards & Conventions Conflict
- **Location:** `test/test_widget.py:596-597`
- **Evidence:**
  ```python
  # Undo the size override from `setup_io` so `get_tty_size` is called.
  monkeypatch.setattr(yuio.widget.RenderContext, "_override_wh", None)
  ```
  `setup_io` (`test/conftest.py:290-369`) never touches `_override_wh`; it patches
  `yuio.term.get_tty_size` (`test/conftest.py:327-330`). `_override_wh` is set by the `rc` fixture
  on an *instance* (`test/conftest.py:162`) and by `IOMocker.mock` on the class with a restore in
  `finally` (`test/conftest.py:1086`, `1102`). The class default is already `None`
  (`yuio/widget.py:481`), and this test uses neither `rc` nor `io_mocker`.
- **Verified:** deleting both lines leaves the test green.
- **Why this matters (in plain terms):** a defensive line that does nothing, justified by a comment
  that misnames its cause. Cheap to remove; left in, it teaches the next reader that `setup_io`
  overrides render sizes, which it doesn't.
- **Related questions:** Q8 (answered)
- **Standard or precedent:** `CLAUDE.md`, "Comment etiquette" rules 2 and 3 ("If something doesn't
  add value or is obvious from code, cut mercilessly"; "Comments must describe current state of
  code").
- **Specialist to consult:** N/A
- **Severity:** Polish
- **Suggested next step:** delete both lines.

---

**JD-009: `TestPublicationOrder` lives in the wrong file and over-constrains what it checks**

- **Protocol:** Clarifying-Question Sweep
- **Location:** `test/test_io.py:1021-1057`
- **Evidence:**
  ```python
  source = pathlib.Path(yuio.term.__file__).read_text(encoding="utf-8")
  ...
  other_lines = [n.lineno for n in assigns if n.lineno not in flag_lines]
  assert not other_lines or max(other_lines) < min(flag_lines), (
      f"{func.name} assigns a gated global after publishing its flag"
  )
  ...
  assert checked == {
      "_prepare_tty", "_prepare_color_policy", "_explicit_interactive",
      "_prepare_terminal_theme", "_enable_vt_processing",
  }
  ```
- **What the artifact leaves unclear:** the test claims to check that *gated globals* are assigned
  before their `_PERFORMED` flag, but `other_lines` collects **every** `ast.Assign` in the function,
  local variables included. `yuio/term.py:657` (`explicit = _detect_explicit_color_settings()`) is
  counted as a gated global today; it happens to sit before the flag. Add a local assignment after
  the flag — a log line, a return value — and the test fails with a message about a bug that isn't
  there. The pinned five-name set is a reasonable tripwire but its failure message doesn't say how to
  update it.
- **Why this matters (in plain terms):** a test whose failure message points at the wrong problem
  costs more than no test. And a test in `test_io.py` that parses `yuio/term.py`'s source is not
  where anyone will look for it.
- **Related questions:** Q4 (answered)
- **Standard or precedent:** same-repo precedent — `CLAUDE.md`, "Layout": `test/` holds `test_*.py`
  per module.
- **Specialist to consult:** `structural-analyst` — whether an AST-shape assertion is the right tool
  for the publication-order invariant, or whether the invariant belongs in the code as a helper.
- **Severity:** Worth clarifying
- **Suggested next step:** move to `test/test_term.py`; restrict `other_lines` to assignments whose
  targets are `global`-declared names.

---

**JD-010: Output-stream mocks are used as input legs, with `io.StringIO` annotations that hide it**

- **Protocol:** Clarifying-Question Sweep (naming)
- **Location:** `test/test_io.py:5227-5234`, `5252-5256`, `4889-4892`, `4930-4933`, `5053-5056`
- **Evidence:**
  ```python
  @pytest.fixture
  def answers(self, default_device: int) -> io.StringIO:
      return _MockedOStream("Hii~\n", device=default_device)

  @pytest.fixture
  def default_istream(self, answers: io.StringIO) -> _t.TextIO:
      return answers
  ...
  @pytest.fixture
  def tty_istream(self) -> io.StringIO:
      # Distinct from the answers, so reading the wrong leg can't pass by coincidence.
      return _MockedOStream("typed\n")
  ```
  `tty_istream` is then assigned to `yuio.term._TTY_ISTREAM` (`test/test_io.py:5265`).
- **What the artifact leaves unclear:** a fixture named `tty_istream`, typed `io.StringIO`, returns
  a class called `_MockedOStream` and is installed as the terminal's *input* stream. The suite has a
  purpose-built `_MockedIStream` (`test/conftest.py:1245`) used everywhere else for input legs.
- **Why this matters (in plain terms):** three words in that one fixture point three different ways
  (`istream`, `StringIO`, `OStream`). A reader checking whether a test reads or writes a given leg
  has to open the mock class to find out.
- **Related questions:** Q4 (answered)
- **Standard or precedent:** same-repo precedent — `test/conftest.py:123-125` (`istream` returns
  `_MockedIStream`).
- **Specialist to consult:** N/A
- **Severity:** Worth clarifying
- **Suggested next step:** annotate these as `_t.TextIO`, and add a one-line comment saying that a
  writable StringIO is used because the test needs to read back what the prompt echoed.

---

**JD-011: The shared `monkeypatch` unwinds after `setup_io`'s cleanliness asserts, and three tests hand-roll around it**

- **Protocol:** Hidden-Assumption Audit
- **Location:** `test/conftest.py:290-369` (the `setup_io` fixture); workarounds at
  `test/test_io.py:1879-1884`, `3273-3277`, `5324-5330`; mixed-style fixtures at
  `test/test_io.py:5264-5267` and `test/test_io.py:3059, 3069, 3081, 3097`
- **Evidence:**
  ```python
  # test/test_io.py:1879
  # Own context, since the shared `monkeypatch` undoes too late.
  with pytest.MonkeyPatch.context() as mp:
  ```
  repeated verbatim three times. And in one fixture both styles appear together:
  ```python
  # test/test_io.py:5264-5268
  yuio.term._TTY_OSTREAM, yuio.term._TTY_ISTREAM = tty_ostream, tty_istream
  yuio.term._COLOR_SUPPORT = yuio.term.ColorSupport.NONE
  monkeypatch.setattr("yuio.term._IN_CI", False)
  monkeypatch.setattr("yuio.term._may_stop_on", lambda *_, **__: True)
  ```
- **What the artifact assumes:** that a reader knows `setup_io` requests `monkeypatch`
  (`test/conftest.py:294`), so `monkeypatch` is finalized *after* `setup_io`'s teardown — and that
  `setup_io`'s teardown asserts `_STREAMS_WRAPPED`/`_ORIG_STDERR`/`_ORIG_STDOUT` are clean
  (`test/conftest.py:363-365`) before that happens. Anything a test patches that those asserts read
  must therefore be restored by the test itself.
- **Why this matters (in plain terms):** three places needed the same escape hatch and each wrote
  the same one-line comment instead of the mechanism getting a name. A fourth author will hit it and
  write it a fourth time — or, worse, will write a plain `monkeypatch.setattr` and get a confusing
  "this test didn't clean up" failure that points at the fixture, not at their patch.
- **Related questions:** Q6 (answered), OQ3
- **Standard or precedent:** `test/conftest.py:343` shows the team is aware of the ordering ("Via
  `monkeypatch`, so a test's own patch of it is undone first"), so the convention exists but is
  recorded in one comment.
- **Specialist to consult:** N/A
- **Severity:** Worth clarifying
- **Suggested next step:** give the escape hatch a shared helper (e.g. an `early_monkeypatch`
  fixture in `test/conftest.py`) and drop the three copies of the comment; pick one style per
  fixture body.

---

**JD-012: The mocked terminal's `isatty()` and `os.isatty(fileno())` disagree, and nothing records the assumption**

- **Protocol:** Hidden-Assumption Audit
- **Location:** `test/conftest.py:100-105` (`term_device`), `108-110` (`ostream`), `123-125`
  (`istream`), `1340-1353` (`_MockedOStream`), `1262-1265` (`_MockedIStream.fileno`)
- **Evidence:**
  ```python
  @pytest.fixture
  def term_device() -> _t.Iterator[int]:
      # One descriptor for both sides of the mocked terminal, so `_same_device` can
      # stat them. A file, not a pipe: Windows zeroes a pipe's device and inode.
      with tempfile.TemporaryFile() as file:
          yield file.fileno()
  ```
  `_MockedOStream.isatty()` returns `True` unconditionally (`test/conftest.py:1347-1348`), but the
  descriptor it hands out is a temp file, so `os.isatty(stream.fileno())` is `False`.
- **What the artifact assumes:** that production code only ever asks the *stream* whether it is a
  terminal, never the descriptor. True today: the only `isatty` call sites are
  `yuio/term.py:1023` (`stream.isatty()`) and `yuio/term.py:1057` (`a.isatty() and b.isatty()`).
- **What changes if wrong:** the day a code path switches to `os.isatty(fd)` — a plausible move for
  descriptor-passing to child processes, which this change already does
  (`test/test_io.py:6497-6501`) — every mocked-terminal test in the suite starts exercising the
  "not a terminal" branch, and they will mostly still pass for the wrong reason.
- **Why this matters (in plain terms):** this is the single premise the whole new fixture set rests
  on, and it is written down as a comment about Windows pipes rather than as "a mocked terminal is a
  file that lies about being a terminal; don't ask the fd."
- **Related questions:** Q10 (assumed)
- **Standard or precedent:** N/A
- **Specialist to consult:** N/A
- **Severity:** Worth clarifying
- **Suggested next step:** extend the `term_device` comment to name the `stream.isatty()`-only
  assumption.

---

**JD-013: A test class composes two fixture-mixin hierarchies, and which fixture wins is MRO-dependent**

- **Protocol:** Clarifying-Question Sweep
- **Location:** `test/test_io.py:6639-6642`
- **Evidence:**
  ```python
  @pytest.mark.parametrize(("detector", "launch_child"), _CHILD_LAUNCHES)
  class TestABackgroundedChildProcessOnARedirectedDestination(
      _SeparateDestinations, _BackgroundedEdit
  ):
  ```
  `_SeparateDestinations` (`1657-1718`) carries an autouse `setup_io_separate` plus five
  `default_*` fixtures; `_BackgroundedEdit` (`6589-6618`) extends `_EditTest` (`6185-6203`) and
  carries an autouse `pauses` plus a `width` override. `pauses` reads `ostream` (from `_EditTest`, a
  real file) while the assertions read `default_ostream` (from `_SeparateDestinations`).
- **What the artifact leaves unclear:** which `ostream`, `width` and `setup_io*` are in effect, and
  in what order the two autouse fixtures run. Answering it means walking the MRO by hand.
- **Why this matters (in plain terms):** this is the hardest class in the file to read, and it is
  the one testing the subtlest behaviour ("`prog 2>log &` must not stop"). If it ever fails, working
  out *which* leg was wrong starts with reconstructing five levels of fixture inheritance.
- **Related questions:** Q6 (answered)
- **Standard or precedent:** N/A
- **Specialist to consult:** N/A
- **Severity:** Worth clarifying
- **Suggested next step:** add a class-level comment naming which stream each assertion observes,
  or flatten to a single base with explicit fixture overrides.

---

**JD-014: `_DEFERRED_APPEARANCE` marks 28 known-wrong expectations as strict xfail, with no reopen trigger**

- **Protocol:** Scope & Definition-of-Done
- **Location:** `test/test_string.py:26-29` (definition); applied at `6001, 6009, 6106, 6113, 6125,
  6222, 6233, 6245, 6417, 6430, 6438, 6445, 6538, 6942, 6943, 6948, 6954, 6960, 6963, 6964, 6965,
  6967, 6975, 6981, 6987, 6999, 7013` (27 sites, several covering multiple parameters)
- **Evidence:**
  ```python
  _DEFERRED_APPEARANCE = pytest.mark.xfail(
      reason="str() renders capability-free, so it no longer matches these expectations",
      strict=True,
  )
  ```
  Example: `pytest.param("", {}, "────────────────────", marks=_DEFERRED_APPEARANCE)`
  (`test/test_string.py:6942`), while the same commit's
  `TestStrWithoutTheOutputLayer.test_renders_with_no_capabilities`
  (`test/test_string.py:7235-7238`) asserts that `str(Hr())` is `" " * fallback_width`. So the
  xfail'd expectation is not merely failing, it is known to be the wrong value.
- **What the artifact leaves unclear:** whether these come back. The marker name says "deferred";
  the reason text describes a permanent design change. `strict=True` means each one must *keep*
  failing, so they are 28 pinned statements of "this is what we deliberately no longer do."
- **Why this matters (in plain terms):** either there is work outstanding and nobody has written
  down what unblocks it, or there is no work outstanding and 28 expectations are being maintained
  to stay wrong. A reader can't tell which, and the new `test_*_str` tables added alongside already
  carry the correct expectations.
- **Related questions:** Q5 (open — OQ1). If the answer is "permanent," these become deletions
  rather than clarifications.
- **Standard or precedent:** N/A
- **Specialist to consult:** N/A
- **Severity:** Worth clarifying
- **Suggested next step:** answer OQ1; either rename the marker and record a reopen trigger, or
  delete the marked parameters.

---

**JD-015: The new `test_*_str` tables restate case lists that already exist two fixtures above them**

- **Protocol:** Clarifying-Question Sweep (duplication / parametrization)
- **Location:** `test/test_string.py:4758-4772` (`test_format_str`), `4850-4871` (`test_repr_str`),
  `5004-5026`, `5056-5066`, `5350-5391` (`test_join_str`), `5703-5750` (`test_join_repr_str`),
  and the `Indent` / `Hr` tables around `5990-6015` and `6942-7013`
- **Evidence:** the change removed lines like
  ```python
  -        assert str(r) == "".join(part for part in expected if isinstance(part, str))
  ```
  from the colorized tests and replaced them with separate parametrized tables. `test_join_str`
  (`5350-5391`) lists 17 `(value, kwargs, expected_str)` rows whose `value`/`kwargs` are copies of
  rows already present in the sibling colorized `expected` table.
- **What the artifact leaves unclear:** whether the two tables are meant to stay in step. Today a
  case added to the colorized table silently gets no `str()` coverage.
- **Why this matters (in plain terms):** the split is the right call — `str()` genuinely renders
  differently now — but copying the inputs rather than adding a column means two lists drift apart.
- **Related questions:** Q4 (answered)
- **Standard or precedent:** same-file precedent — the surrounding tests already parametrize over a
  single tuple per case.
- **Specialist to consult:** N/A
- **Severity:** Worth clarifying
- **Suggested next step:** add an `expected_str` column to the existing parametrize tables and let
  one table drive both assertions, or add a comment saying the lists are deliberately independent.

---

**JD-016: A parametrize table with eleven unlabelled boolean rows**

- **Protocol:** Clarifying-Question Sweep
- **Location:** `test/test_io.py:3201-3216`
- **Evidence:**
  ```python
  @pytest.mark.parametrize(
      ("in_ci", "console", "stdin_is_tty", "stderr_is_tty", "one_device", "expected"),
      [
          (False, True, True, True, True, True),
          # Each condition alone makes the run non-interactive.
          (True, True, True, True, True, False),
          ...
  ```
  No `ids=`, so a failure reports as
  `test_every_condition_has_to_hold[True-False-False-False-False-False]`.
- **What the artifact leaves unclear:** which case failed. Six booleans in the test ID, in an order
  the reader has to cross-check against the parameter tuple.
- **Why this matters (in plain terms):** this is the table that encodes the product's central rule
  ("is anyone watching?"). When it goes red in CI, the ID should say which arrangement broke.
- **Related questions:** Q4 (answered)
- **Standard or precedent:** same-file precedent — `test/test_io.py:2221` and `5334-5337` both pass
  `ids=`.
- **Severity:** Polish
- **Suggested next step:** add `ids=` with short names (`all-true`, `ci-only`, `no-console`, …).

---

> **Protocol 1 — Clarifying-Question Sweep:** Covered; 15 questions logged, 3 escalated to Open
> Questions. Checked: all 11 files on the scoped list end-to-end (with `test_io.py`,
> `test_string.py` and `test_parse.py` read by section — class outline plus every new class body in
> `test_io.py`).

> **Protocol 2 — Hidden-Assumption Audit:** Findings JD-001, JD-011, JD-012. Checked: the
> `term_device` / `ostream` / `istream` device-sharing premise, the `width` fixture's reach, the
> `monkeypatch` vs `setup_io` teardown ordering, `_MockedOStream` vs `_MockedIStream` capability
> claims, and the `enable_bg_updates=False` lifetime assumption.

> **Protocol 3 — Evidence-and-Reasoning Check:** Finding JD-007. Checked: every explanatory comment
> on a new fixture or table against the code it names — `test/conftest.py:101-103` (verified against
> `yuio/term.py:1042-1060`), `test/conftest.py:131` (verified by `test/test_conftest.py:57-62`),
> `test/test_io.py:2138` and `2412` (falsified — JD-001), `test/test_io.py:2280` (verified),
> `test/test_widget.py:596` (falsified — JD-008), `test/test_app.py:585` and `642` (falsified —
> JD-007), `test/test_io.py:5254` (verified), `test/test_term.py:634` (verified).

> **Protocol 4 — Standards & Conventions Conflict:** Findings JD-002, JD-008, JD-009. Checked:
> `CLAUDE.md` ("Comment etiquette" rules 1-5, "Project Discovery" layout), `CONTRIBUTING.md`,
> `docs/plans/io-devices-and-channels/artifacts/test-strategy.md`,
> `git log --since="90 days ago" --name-only` on `test/`. **Limitation:** no ADRs are tracked
> (`CLAUDE.md`, "Project Discovery": "ADRs: none tracked") and there is no test-authoring standards
> document, so Protocol 4 ran against comment etiquette plus same-repo precedent. The absence of a
> written test-fixture convention is itself the root cause of JD-003, JD-004 and JD-011: six wiring
> mechanisms coexist because nothing says which one is the convention.

> **Protocol 5 — Specialist-Domain Boundary:** Three handoffs, listed in the summary below. No
> specialist analysis was attempted.

> **Protocol 6 — Scope & Definition-of-Done:** Findings JD-005, JD-014. Checked: what each new
> fixture owns and releases, what `_DEFERRED_APPEARANCE` commits the team to, whether the job-control
> harness cleans up its process groups (`test/test_io.py:5487-5497` — it does), and whether the
> suite's own leak assertions (`test/conftest.py:302-323, 362-369`) still cover the new globals
> (they do: `_OUTPUT`, `_STDERR_CHANNEL`, `_STDOUT_CHANNEL`, `_PROMPT_STATE`,
> `_INTERACTIVE_POLICY_PERFORMED`, `_VT_PROCESSING_PERFORMED` are all asserted).

> **Protocol 7 — YAGNI Evidence Sweep:** Six advisory candidates, in their own section below.

> **Protocol 8 — Plain-Language Reframing:** The restatement above is coherent for the production
> idea and stops being coherent at "in six different ways," which is where JD-004 sits. Nothing else
> in the restatement exposed a hole the tests handwave; the job-control harness in particular reads
> as genuinely irreducible complexity rather than hidden complexity.

## YAGNI Candidates (advisory — not severity-ranked)

**Y1: Five combination rows in the interactivity truth table**

- **Location:** `test/test_io.py:3208-3214` (rows 7-11)
- **(a) Failing evidence type:** no user-described need, no named dependency, no production code
  path that breaks. The table's own comment states the claim being proven — "Each condition alone
  makes the run non-interactive" — and rows 2-6 prove it; row 1 proves the all-true case. Rows 7-11
  are two- and three-condition combinations.
- **(b) Matched anti-pattern:** symmetry / completeness tests.
- **(c) Simpler form considered:** six rows with `ids=` (which also resolves JD-016). The
  combinations can only fail independently if `interactive()` is not a conjunction, and rows 2-6
  already establish that each conjunct is load-bearing.
- **Recommended resolution:** replace with the simpler form.

**Y2: A test for the job-control harness's own argument guard**

- **Location:** `test/test_io.py:5851-5868`
  (`TestJobControlHarnessReach.test_a_job_that_cannot_be_backgrounded_is_rejected`), guarding
  `test/test_io.py:5518-5522`
- **(a) Failing evidence type:** no documented incident, no production path. The guarded boundary is
  internal to the test file; its only caller is a test author who would get an immediate, obvious
  failure from the harness itself.
- **(b) Matched anti-pattern:** defensive code at a trusted internal boundary, plus tests for the
  harness rather than the product.
- **(c) Simpler form considered:** keep the `raise ValueError` (cheap, self-documenting), drop the
  test. The loop-and-collect structure also hand-rolls what `@pytest.mark.parametrize` does.
- **Recommended resolution:** move to `## Deferred (YAGNI)`; reopen trigger — a real bug caused by
  the harness silently accepting an impossible mode.

**Y3: Two `_t.Protocol` classes describing single-implementation fixture callables**

- **Location:** `test/test_io.py:2524-2533` (`MakeDestination`),
  `test/test_io.py:9150-9157` (`MakeDefaultDestination`)
- **(a) Failing evidence type:** no second implementation, no public API, no named dependency. Each
  Protocol has exactly one factory behind it.
- **(b) Matched anti-pattern:** single-implementation interface.
- **(c) Simpler form considered:** one shared fixture in `test/conftest.py` with keyword arguments
  and defaults; callers annotate with `_t.Callable[..., yuio.io._Output]` or nothing. Note the
  project is pyright-strict (`CLAUDE.md`, "Frameworks/tooling"), so *some* annotation has value —
  the Protocol classes specifically do not.
- **Recommended resolution:** replace with the simpler form, alongside JD-004.

**Y4: Helper-level parse tests that restate cases already covered through the flag tables**

- **Location:** `test/test_term.py:291-337` (`test_parse_color_setting_*`, 4 tests / ~36 cases) and
  `test/test_term.py:386-410` (`test_parse_interactive_setting_*`, 3 tests / ~23 cases), against the
  flag tables at `test/test_term.py:344-375` and `414-440`
- **(a) Failing evidence type:** no incident, no regression cited. Values like `maybe`, `t-r-u-e`,
  `y_e_s`, `y`, `n` appear in both layers.
- **(b) Matched anti-pattern:** symmetry / completeness tests.
- **(c) Simpler form considered:** keep the helper-level tests only for shapes the flag tables can't
  express (casefolding, the `ansi_256` / `ansi-256` / `ansi256` spellings), drop the overlap.
- **Recommended resolution:** replace with the simpler form. Advisory only — the overlap is cheap
  and the helper is genuinely new in this commit, so "cite missing evidence and keep" is a defensible
  answer if someone names a spelling regression this guards against.

**Y5: Two harness self-tests that assert stdlib behaviour**

- **Location:** `test/test_conftest.py:12-22` (`TestMockedOStream`, `TestMockedIStream`)
- **(a) Failing evidence type:** no incident. `_MockedOStream().fileno()` raising
  `io.UnsupportedOperation` is inherited `io.StringIO` behaviour
  (`test/conftest.py:1350-1353` delegates to `super().fileno()`).
- **(b) Matched anti-pattern:** tests for behaviour the project doesn't own.
- **(c) Simpler form considered:** drop these two classes. Note the other two classes in the same
  file (`TestMockedTerminal`, `TestMergedOStreams`, `test/test_conftest.py:25-62`) **do** pay off:
  they pin the device-sharing premise that the entire channel-grouping story rests on, which
  `test-strategy.md` explicitly calls load-bearing. This candidate covers only the first two.
- **Recommended resolution:** move to `## Deferred (YAGNI)`; reopen trigger — `_MockedOStream` or
  `_MockedIStream` stops inheriting from `io.StringIO` / `_t.TextIO`.

**Y6: A no-op defensive monkeypatch**

- **Location:** `test/test_widget.py:597` (also filed as JD-008 for the comment-standard violation)
- **(a) Failing evidence type:** none — verified to have no effect.
- **(b) Matched anti-pattern:** defensive code at a trusted internal boundary.
- **(c) Simpler form considered:** delete the line and its comment.
- **Recommended resolution:** replace with the simpler form (delete).

## Junior-Developer Review Summary

### What I Don't Understand Yet

- **OQ1** — Is `_DEFERRED_APPEARANCE` a deferral or a permanent change? 28 strict-xfail expectations
  hang on the answer (JD-014).
- **OQ2** — Are the four `setup_io` overrides in `test_term.py` a deliberate opt-out idiom or
  accidental name collisions? Two of them have no other effect (JD-002).
- **OQ3** — Is `_install_io_state` meant to be the single entry point? Six mechanisms currently
  compete (JD-003, JD-004, JD-005).

### What the Artifact Seems to Assume

- That the `width` fixture controls report wrapping in the skip-report classes. It does not
  (JD-001, verified). If anyone acts on the comment, they change a number and see nothing happen.
- That a mocked terminal's `isatty()` and its descriptor agree. They don't (JD-012). Safe today
  because `yuio` only calls `stream.isatty()`; the day a code path asks `os.isatty(fd)`, the mocked
  terminals silently become non-terminals across the whole suite.
- That an `_Output` built with `enable_bg_updates=False` needs no teardown (JD-005). True today; the
  three fixtures that do stop theirs say otherwise, and nothing reconciles the two stories.
- That readers know `setup_io` requests `monkeypatch`, so the shared monkeypatch unwinds after
  `setup_io`'s cleanliness asserts (JD-011). Three tests hand-rolled around it with the same
  one-line comment.
- That `test_recognized_flags_are_pinned` keeps `yuio.app` in step with `yuio.term`'s argv scan
  (JD-007). It compares against a literal in the test file; the scan's literals are untested.

### Where the Artifact Conflicts with How We Already Work

- `test/test_widget.py:596` states a cause that isn't true — `CLAUDE.md` "Comment etiquette" rule 3
  (JD-008). `test/test_io.py:2138` and `2412` do the same (JD-001).
- `TestPublicationOrder` parses `yuio/term.py` from inside `test/test_io.py`, against the repo's own
  one-test-file-per-module layout (`CLAUDE.md`, "Layout") (JD-009).
- Four classes in `test_term.py` opt out of the suite-wide autouse `setup_io` that every other class
  inherits (JD-002).
- **Limitation:** no ADRs are tracked and there is no test-authoring standards document. That gap is
  itself the root cause of JD-003, JD-004 and JD-011 — six wiring mechanisms coexist because nothing
  records which one is the convention.

### Where a Specialist Should Take Over

- **`concurrency-analyst`** — `test/test_io.py:210-264`
  (`test_concurrent_setups_build_once_and_lose_no_ones_theme`, 8 threads on a barrier with a
  `time.sleep(0.05)` inside a patched `__init__`) and `test/test_io.py:2028-2050`
  (`test_concurrent_messages_on_one_channel_arrive_whole`, 8 threads × 50 unbuffered writes).
  Generalist observation: both tests depend on real thread interleaving and a timing sleep to hit
  the window they are testing; whether they actually reach it, and whether they can flake, is not
  something I can judge.
- **`devops-engineer`** — the job-control harness, `test/test_io.py:5400-5637`. Generalist
  observation: it forks a pty-backed shell, manipulates process groups and `SIGTTOU`/`SIGTSTP`,
  kills session groups on timeout (`5487-5497`), and carries a 60-second deadline per job. Whether
  it is safe on the project's CI runners, and whether the kill path can ever orphan a group, needs
  someone who owns CI.
- **`structural-analyst`** — `test/test_io.py:1021-1057` (`TestPublicationOrder`). Generalist
  observation: an AST-shape assertion is standing in for an invariant the code cannot express; there
  may be a better home for it than a test that over-matches on every assignment in a function
  (JD-009).

### What "Done" Looks Like — and What It Doesn't

The tests themselves have a clear definition of done: 819 pass in about 5 seconds, the suite's own
leak assertions (`test/conftest.py:302-323, 362-369`) cover every global the change introduced, and
platform gating is explicit via the `linux`/`darwin`/`windows` marks. That part is in good shape.

What is not settled: whether `_DEFERRED_APPEARANCE` has an exit condition (OQ1/JD-014), and who owns
the `_Output` objects that eleven test bodies build and never stop (JD-005). Neither blocks the
change; both are loose ends that will cost someone time later.

### What the Artifact Includes That Has No Evidence of Being Needed

Six advisory candidates, detailed above: five combination rows in the interactivity truth table
(Y1, replace with the simpler form); a test for the harness's own argument guard (Y2, defer);
two single-implementation `Protocol` classes for fixture callables (Y3, replace as part of JD-004);
overlapping helper-level parse tests (Y4, replace with the simpler form — weakest of the six);
two harness self-tests asserting stdlib behaviour (Y5, defer — note the other two classes in the
same file are load-bearing and should stay); and one no-op defensive monkeypatch (Y6, delete).

Everything else in the diff passed the evidence test. In particular the pty-based job-control
harness, the `merged_ostreams` real-file fixture, and the `run_isolated_snippet` subprocess tests all
earn their complexity: each tests something that cannot be reached in-process, and
`test-strategy.md` records the reasoning for two of the three.

### The Artifact in Plain Terms

Every message now names where it is going, only messages headed for the terminal the progress bars
use have to take turns with the drawing, and whether anyone is watching is decided once at startup.
The tests build a fake terminal out of one temp-file descriptor shared by a fake input and a fake
output stream, install it through an always-on fixture, and then — for anything that needs a
different arrangement — rebuild that wiring on top of the always-on one.

Said out loud, the last clause is where it stops sounding clean. There are six ways to do that
rebuild, five identical copies of one teardown fixture, four silent opt-outs of the always-on one,
and three fixture overrides that turn out to do nothing. None of that makes the tests wrong; all of
it makes them harder to change than the code they cover.
