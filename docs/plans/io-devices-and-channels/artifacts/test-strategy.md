# Test Strategy: IO Channels and Shared Destinations

> **Partly superseded.** This is a round-1 record, written against a design that was replaced in round 2, and it is kept as written rather than edited. Two of its findings are withdrawn, and one is re-scoped:
>
> - **T2 is withdrawn.** It asserts that two unrelated terminal-flagged terminals are one destination, which is the classification rule the adopted design deletes.
> - **T5 is withdrawn.** It asserts that the default channel re-resolves its destination on each use and follows a rebound process stream. Channels bind at setup and do not re-resolve.
> - **S1's stated rationale no longer holds**, since it rests on T2. The decision to skip that test still stands, for a different reason: two different terminals are now distinguished automatically, because they are not the same open place.
> - **The real-file fixture is more load-bearing than this document scopes it.** With mocked streams no longer reporting a shared descriptor, real files are the only way to test the sharing side of grouping at all, for any redirection shape.
>
> Three tests named in the implementation plan have no finding here and should be read from the plan instead: the caller-constructed-independence test, the bind-at-setup test, and the Windows console-sharing test.


## Scope

Read in full: `feature-specification.md`, `artifacts/decision-log.md` (26 decisions), `artifacts/team-findings.md` (F1–F39), `artifacts/feature-technical-notes.md` (T1–T3), `docs/plans/yuio-io-source-bugs.md` (9 defects, 3 P1). Read in full: `test/conftest.py` (1575 lines) and the class structure of `test/test_io.py` (4649 lines, 233 tests across 27 classes). Read targeted sections of `test/test_io.py` (`TestSetup`, `TestMessage`, `TestMessageChannel`, `TestSuspendOutput`, `TestAskNonInteractive`, `TestAskNoColor`, `TestWaitForUser*`, `TestEditUnix/Linux/Windows`, `TestTaskBackground`) and `test/test_exec.py`, `test/test_public_exports.py` (full, 49 lines), and `yuio/io.py` (`_IoManager.__init__`, `get_term`, `orig_stdout`/`orig_stderr`, the editor subprocess launch) and `yuio/term.py` (`Term.is_tty`, `get_term_from_stream`). No branch was specified; working tree is `main`.

## Summary

Verified F20 directly against `test/conftest.py`: the autouse `setup_io` fixture (`test/conftest.py:200-265`) wires `yuio.term._TTY_OUTPUT`/`_TTY_INPUT` (lines 233-234) and the `_IoManager`'s own destination (line 241, `term` passed positionally so `self._term = term`, `yuio/io.py:4547`) to the *same* `term` fixture object, and `IOMocker.mock()` (`test/conftest.py:945-947`) separately aliases `sys.stdout`/`sys.stderr`/`sys.stdin` onto that same buffer. This makes roughly a third of the spec's committed decisions (D9, D19, D22, D6's terminal-grouping clause) structurally unobservable today. The fix is additive, not a rewrite: the `stdout`/`stderr` fixtures (`test/conftest.py:104-111`) are *already* independent buffers, already wired through `_IoManager`'s existing `_out_term`/`_err_term` machinery, and are simply unused by any assertion today (only one test, soon obsolete, touches them). The missing piece is narrower: a way for a specific test class to make the *default channel's* destination differ from *the terminal*, following the class-local-fixture-override idiom the suite already uses four times (`TestAskNonInteractive`, `TestAskNoColor`, `TestWaitForUserNoColor`, `TestSetup`). Migration cost for existing tests is small and quantified below (one obsolete test, four `term=` call sites, none needing rework). No pseudo-terminal is needed for any behavior identified; one prior conclusion is revised (`test_public_exports.py`'s guarantee is one-directional) and one fixture defect is flagged as a prerequisite fix (`_MockedOStream.fileno()` returning a hardcoded `1`, `test/conftest.py:1204-1205`, which is unsafe once file-identity comparison exists).

| Priority | Count |
|----------|-------|
| High     | 13    |
| Medium   | 9     |
| Low      | 2     |
| Skipped  | 7     |

Full analysis written to: `/home/taminomara/p/yuio/docs/plans/io-devices-and-channels/artifacts/test-strategy.md`

## Q1: What must change in the harness, concretely

**What is genuinely blocked vs. what merely lacks a fixture.** Three things are blocked by construction today, not by missing convenience:

1. `ask()`'s new default routing (D9) cannot be exercised, because the manager's own destination (`self._term`, `yuio/io.py:4547`) is forced by `test/conftest.py:241` to be the exact object `yuio.term._TTY_OUTPUT`/`_TTY_INPUT` point to. Any assertion that "the prompt landed on the channel's destination, not the terminal" is comparing a buffer to itself.
2. The "invisible prompt" trade-off the spec states up front (Outcome, `feature-specification.md:34`; F4) — destination redirected, input stream still a terminal — requires the destination's *output* side and the terminal's *input* side to be independently controllable. Today they are the same `Term` object, so this state cannot be constructed at all.
3. D6's second stage (file identity) has no existing test path: no file-identity comparison exists anywhere in the source tree today (`grep -rn "st_ino\|sameopenfile\|fstat"` over `yuio/` and `test/` returns nothing), and the in-memory buffers (`_MockedOStream`) that back every current fixture have no real OS file identity to compare.

Everything else — D8 (heading state per destination), D10/D13 (redirected-input opt-in and EOF), D12/D15 composition, D19 (skip report), D20 (choice listing), D22 (resume notice) — merely lacks a convenient fixture combination; the underlying seams (`Term` dataclass flags, `yuio.term._is_foreground`, `yuio.term._IN_CI`, `yuio.widget._event_stream`) already exist and are already monkeypatched by existing tests.

**Concrete fixture shape.** Do not modify the autouse `setup_io` fixture's default wiring — roughly 4600 lines of `TestMessage`/`TestTask`/`TestAsk`/widget tests correctly and intentionally rely on the default channel, `io_mocker`, and the terminal sharing one buffer, and touching that default would force a mechanical rewrite of the majority of the suite for no behavioral gain. Instead:

- For `yuio.io.stdout` / `yuio.io.stderr` (D5): no new fixture is needed. `test/conftest.py:104-111`'s `stdout`/`stderr` fixtures are already separate `_MockedOStream` instances, and `_IoManager.__init__` (`yuio/io.py:4540-4545`) already builds `_out_term`/`_err_term` from them via `orig_stdout()`/`orig_stderr()`. This plumbing is currently exercised by exactly one test (the `to_stdout=True, to_stderr=True` exclusivity check, `test/test_io.py:578-585`, which tests the error message rather than content). New tests for the standard-stream channels can assert directly against `stdout.getvalue()`/`stderr.getvalue()`, exactly as `TestMessage` asserts against `ostream.getvalue()`.
- For "the default channel's destination differs from the terminal" (D9, D19, D22, D6's terminal-grouping clause): add a new test class that follows `TestSetup`'s existing pattern (`test/test_io.py:22-31`) of a class-local autouse fixture that replaces the shared one rather than composing with it. Concretely: construct a second `Term` (a plain, non-tty-flagged buffer pair, reusing `_MockedOStream`/`_MockedIStream`) for the manager's own destination, while independently setting `yuio.term._TTY_OUTPUT`/`_TTY_INPUT` to a *third*, tty-flagged buffer pair representing "the terminal" reachable via `yuio.term.get_tty()`/named on `ask(term=...)`. This gives three independently controllable legs — the terminal, the default channel's destination, and (via the existing `stdout`/`stderr` fixtures) the standard-stream channels — using only dataclass fields (`ostream_is_tty`, `istream_is_tty`) that already exist on `Term`. No conftest.py rewrite; one new, scoped fixture block.

  **Correction, established by execution during implementation.** This recommendation is not workable as written, and the implementation inverted it. Two reasons, the first fatal:

  1. `monkeypatch.setattr("yuio.term._TTY_OUTPUT", ...)` layered over `setup_io` breaks the *next* test. `monkeypatch` records the value `setup_io` installed, `setup_io`'s teardown `del`s the attribute, and `monkeypatch.undo()` — which runs after, confirmed with `pytest --setup-show` — puts it back, so the next test trips `assert not hasattr(yuio.term, "_TTY_OUTPUT"), "previous test didn't clean up"`. Repointing the terminal would need hand-rolled save-and-restore.
  2. `io_mocker`, `rc`, `ctx` and `RcCompare` all derive from the `term` fixture. Making `term` mean the default channel's destination binds all of them to the wrong leg, so every widget-driving test in the class would need its own mocker override.

  What was built instead: `term`/`ostream`/`istream` keep meaning the terminal everywhere in the suite, and a *new* pair backs the default channel. Only one new pair is needed, since `setup_io` already sets `_TTY_OUTPUT = term.ostream`. This also composes with `setup_io` rather than replacing it — which is what the cited precedent, `TestSetup`, actually does.
- For D6's file-identity stage: add a `real_file` (or similarly named) fixture built on `tmp_path`, opening one real file and constructing a second stream object aliased to the same OS file via `os.fdopen(os.dup(fd))` — this is the direct analogue of a shell's `program > out.log 2>&1`, which is the realistic case D6's second stage exists for. The order matters: `program 2>&1 > out.log` leaves errors on the terminal and is precisely the shape this fixture does *not* model (decision-log D6 rationale). This is new infrastructure, but small, additive, and does not touch existing fixtures.
- **Prerequisite fix, not optional:** `_MockedOStream.fileno()` (`test/conftest.py:1204-1205`) returns a hard-coded `1` for every instance. Once the implementation calls `.fileno()`/`os.fstat()` to compare file identity, two unrelated `_MockedOStream` instances will report the *same* fd number, and `os.fstat(1)` inside the test process resolves to the real process stdout — a real false-positive hazard for the exact "in-memory buffers are always distinct" rule the spec commits to (T1 third stage, F11). This must be fixed (e.g., raise from `fileno()`, or return a per-instance sentinel that a real `os.fstat` call fails on) before D6-stage-2/stage-3 tests can be trusted, independent of whether real-file tests are added.

## Q2: Which behaviors need buffers, which need real files, and does anything need a pseudo-terminal

**In-memory buffers suffice for:** D8 (heading state per destination — pure bookkeeping over write calls), D6's first stage (two `Term` objects with `ostream_is_tty=istream_is_tty=True` on unrelated buffers — the rule groups on the *boolean*, not on shared hardware, which is the whole point of the "two different terminals are one destination" deferral), D6's third stage (buffers with no comparable identity), D9/D10/D13 (prompt routing, redirected-input opt-in, EOF handling), D12's half-open case (asymmetric `ostream_is_tty`/`istream_is_tty` on one `Term` — already the pattern `TestAskNonInteractive.term`, `test/test_io.py:1558-1568`, uses), D14/D20 (prompt-style ladder, choice listing), D15 (CI detection — a module-level flag, `yuio.term._IN_CI`, already monkeypatched in `test/test_term.py:314`), D19 (skip report), D22 (resume notice — `yuio.term._is_foreground` is already monkeypatched by `TestTaskBackground`, `test/test_io.py:3222-3227`), and the two split write-failure rows (F16) via a stub stream whose `.write()` raises the specific exception type the implementation must special-case.

**Real files are needed for:** D6's second stage specifically — file identity is an OS-level property (`st_dev`/`st_ino` or platform equivalent) that `io.StringIO`/`_MockedOStream` cannot possess. This is an integration-level test: open a real file via `tmp_path`, obtain two distinct stream objects backed by the same OS file (`os.dup`, mirroring shell `2>&1`), and assert the two destinations share heading-separation state. No other committed behavior needs a real filesystem object.

**Pseudo-terminal: not needed, and I concur with the prior reviewer's conclusion, with evidence.** Every committed behavior in the spec reduces to one of: (a) which stream object a write lands on, (b) boolean flags on the `Term` dataclass (`ostream_is_tty`, `istream_is_tty`, `color_support`), (c) a small number of already-monkeypatched module-level seams (`yuio.term._is_foreground`, `yuio.term._IN_CI`, `yuio.term._enter_raw_mode`, `yuio.widget._event_stream`), or (d) subprocess argument wiring (D16). Nothing in the spec depends on observing actual terminal control-sequence semantics, real raw-mode behavior, real `SIGWINCH`/foreground-process-group signaling, or genuine multi-process terminal ownership — the abstraction boundary (`Term`, `_is_foreground`, `_enter_raw_mode`) already exists precisely to keep those out of the test surface, and `IOMocker.mock()` already replaces `_enter_raw_mode` with `contextlib.nullcontext()` (`test/conftest.py:941-944`). The one place a real subprocess *is* already used — `TestEditUnix`/`TestEditWindows` (`test/test_io.py:1783-1869`), which run actual shell/`.bat` editor commands — does not need a PTY either, and is discussed under D16 below.

## Q3: Migration cost for existing tests, and can it be staged

Quantified directly against `test/test_io.py` (4649 lines):

- `to_stdout=`/`to_stderr=` combined: **1 site** (`test/test_io.py:582`), and it is the exclusivity-error test (`test_raw_err`, lines 578-585) that D4 removes outright — the four-way mutual-exclusion check at `yuio/io.py:2651` disappears, so this test becomes dead code, not a rewrite target.
- `term=` on a message call or `MessageChannel(...)`: **4 sites** — two are `yuio.io.setup(term=term)` (`test/test_io.py:56,87`), which D2/D23 do not touch (setup keeps configuring the default channel); one is the same `test_raw_err` line already counted; one is `MessageChannel(term=new_term, width=width)` (`test/test_io.py:3440`), which already matches D5's post-change constructor shape (one destination argument plus formatting overrides) and needs no change.
- The five formatting scalars D4 removes from message calls (`width`, `theme`, `multiline`, `highlighted`, `max_depth`): **0 sites** in `test/test_io.py` pass any of them to a message method — this matches decision-log D4's own evidence ("no call site anywhere in the package, its tests, its examples, or its documentation passes any of them to a message method").
- `make_repr_context` (module-level, removed by D25): **19 call sites** across `test/*.py`, `yuio/*.py`, and examples combined (not isolated to tests); each needs to become `<channel>.make_repr_context(...)`, a one-line rename with no assertion changes, since the channel-level method already exists and is unaffected by D25.

**Conclusion: no staging is required for existing-test migration.** The total footprint is one obsolete test and a handful of trivial renames, not a sweep of the 4649-line file — because destination-on-call syntax was already barely used in tests (D4's own rationale). The actual cost center is net-new test authoring for previously-unobservable behavior (the Findings below), which *should* be staged, by decision group, in roughly this order: (1) D5 standard-stream channels + D8 per-destination heading state — foundational, and unlocks the assertion style everything after it needs; (2) D9/D10/D11/D19 prompt routing and the skip report — the spec's stated headline outcome; (3) D6 stage 2 (file identity) + T2 (suspension scoping) — needs the new real-file fixture; (4) D12/D15/D22 composition edge cases; (5) D16 subprocess stream pinning + D3 forced-colour depth/theme; (6) the three P1 bug regression tests, which can land earlier and independently (Q5).

## Q4: `test_public_exports.py` and sequencing

Read the full file (49 lines, one test function, `test/test_public_exports.py:26-49`). Verified mechanism: for each top-level module, it collects every name in `module.__dict__` that looks public, and asserts each one is listed in that module's `__all__`. **This is one-directional.** It reliably catches every *added* public name that isn't declared in `__all__` — a hard, same-run CI failure — but it does not check the reverse: a stale `__all__` entry for a name that no longer exists on the module produces no failure from this test at all (the loop only ever iterates `module.__dict__.items()`, never `module.__all__` itself). I'm revising the brief's framing here: the test notices every *added* public name; it does not, by its own logic, notice every *removed* one — removal is caught downstream, if at all, by whatever else still references the name (an import, a doc build, another test), not by this file.

Sequencing implications:

- Any commit introducing a new public name — `yuio.io.stdout`, `yuio.io.stderr`, the `term=`/`allow_redirected_input=` question arguments (these are parameters, not module names, so exempt), any new class — **must** add it to that module's `__all__` in the same commit, or `poe test` fails immediately. This is a strong, already-enforced forcing function; no special sequencing plan is needed for additions beyond "don't split the PR."
- Removed module-level names (`make_repr_context` at module scope, per D25) must have their `__all__` entries deleted by hand; nothing here verifies that step. Recommend a plain `grep -n "make_repr_context" yuio/io.py test/*.py docs/source` pass as part of the same change, rather than trusting this test to catch a stale reference.
- T3's lazy-attribute mechanism (a `__getattr__` hook plus a `TYPE_CHECKING`-only declaration block) creates a session-order risk specific to this test: if the hook self-caches its result into `module.__dict__` on first access (the standard way to make a module `__getattr__` idempotent), whether `test_export_consistency[io.py]` "sees" `stdout`/`stderr` at all depends on whether some earlier test in the same session already triggered access. If it hasn't, this test silently examines nothing for those two names — not a false failure, but no assurance either. Recommend one direct, explicit test (Finding below) that does not rely on incidental ordering.

## Q5: The three P1 bugs — regression tests and harness dependency

None of the three depends on the harness changes recommended above; all are testable with fixtures that exist today.

- **BUG-A3** (theme argument silently discarded, `yuio/io.py:725`): fully reproducible with the existing `theme`/`ctx` fixtures (`test/conftest.py:120-121,146-154`), mirroring the bug report's own verified repro. One sequencing note: anchor the regression test on `MessageChannel(theme=...).make_repr_context()` (the channel-level form), not on the module-level `yuio.io.make_repr_context(theme=...)` form — D25 removes the module-level factory outright, so a test written against it becomes dead code the moment the channels feature lands, while the channel-level form is unaffected by D4/D25 and survives unchanged. If this bug ships first (as planned), write the regression test in the channel-level form from the start rather than migrating it later.
- **BUG-A1/BUG-A2** (`str()` on a lazily-formatted value crashes on a worker thread / starts a thread and installs a signal handler, `yuio/string.py:3056-3058`): the bug doc's own reproduction (thread-pool `str(yuio.string.Format(...))`, and a before/after thread-count and `signal.getsignal` check) needs no yuio test fixture at all — it is a bare subprocess/thread-pool check. Two distinct regression tests are warranted at two different times: one against whatever interim fix ships first (if the bug is fixed before this feature lands, it needs its own test now), and a second, new one specific to D26's actual contract once the channels feature lands — that a process which imports `yuio.string` but never `yuio.io` renders with "no capabilities" rather than starting background work (decision-log D26: "a program that never imports the output layer renders without capabilities rather than starting background work; nothing is cached between conversions"). That second test needs process isolation (a `subprocess.run([sys.executable, "-c", ...])` check, the same technique the bug doc already validated by direct execution) since any earlier import of `yuio.io` in the same test session would already have registered D26's factory and invalidate the "never imported" premise.

## T# Contradiction Findings

None. T1, T2, and T3 are treated as committed mechanics throughout this plan. T1's ordering (terminal-first, then file identity, then "always distinct") is directly testable as three separate Findings below; T2's per-destination suspension scoping is testable once T1's grouping is testable (T2 has no independent mechanism, it reuses T1's grouping); T3's shape is testable as stated (Finding below), with the one caveat noted in Q4 about `test_public_exports.py`'s incidental, order-dependent visibility of lazily-cached attributes — that is a test-suite risk to manage, not a disagreement with T3 itself.

## Coverage Assessment

Before this feature, the areas it touches are reasonably well covered for *single-destination* behavior: `TestMessage`, `TestAsk`, `TestAskTyping`, `TestAskNoColor`, `TestWaitForUser*`, `TestSecret*` exercise the full happy-path and several edge cases of the current (always-terminal) model in detail, and the class-local fixture-override idiom used there is exactly the mechanism new cross-destination tests should extend. Coverage is effectively absent for anything requiring two *distinct, independently observable* destinations at once: heading-separation scoping, suspension scoping, prompt routing away from the terminal, the skip-question report's destination, the backgrounded-resume notice, and file identity — all zero today, confirmed by grep (no "resume" test, one CI test that is about color support rather than prompt suppression, no enum/choice `ask()` test, and the F20 fixture analysis above). The child-process stream-pinning surface (D16) is exercised end-to-end via real subprocesses (`TestEditUnix`/`TestEditWindows`) but never inspects which streams the child receives, so the specific behavior D16 adds (stderr pinning) has no test today and no code today (`yuio/io.py:2019-2024` only pins two of three streams).

## Findings

**T1: Heading separation is scoped to the destination, not the manager**
- **Priority:** High
- **Test level:** Unit
- **Entry point:** `yuio/io.py:4708-4716` (current manager-wide separation flag), governed by D8, T1
- **Gap type:** Untested (currently unobservable per F20)
- **Test approach:**
  - **Behavior:** a heading gains a blank line above it only when something was already written to *that same* destination; writing to one destination must not affect another's separation state.
  - **Stubs:** two `MessageChannel`s constructed against two unrelated, non-tty `io.StringIO`-backed destinations (no new fixture needed beyond two buffers).
  - **Input/Action:** write a message to channel A, then a heading to channel B (nothing written to B yet); separately, write to channel B twice.
  - **Expected output:** B's first heading has no leading blank line despite A having output; B's second heading does get one, driven only by B's own history.
- **Brittleness assessment:** Durable — asserts the exact behavioral commitment in D8's rationale ("since a reader only ever sees one destination, the state governing spacing has to be scoped the same way"), using only the public write API and rendered output, no internal flag inspection.

**T2: Two destinations that are both terminals are treated as one place, even though they are different objects**
- **Priority:** High
- **Test level:** Unit
- **Entry point:** governed by D6 (first stage), T1
- **Gap type:** Untested
- **Test approach:**
  - **Behavior:** the grouping rule tests "both are terminals," not "the same terminal" — two unrelated `Term` instances with `ostream_is_tty=istream_is_tty=True` on different buffers must be treated as one destination.
  - **Stubs:** two `Term` objects, each terminal-flagged, backed by unrelated `_MockedOStream`/`_MockedIStream` pairs.
  - **Input/Action:** write via a channel bound to the first, then a heading via a channel bound to the second.
  - **Expected output:** the second channel's heading gets a blank-line separator because of the first channel's write — the deliberately coarse merge the Deferred section documents.
- **Brittleness assessment:** Durable and important to keep — this is the counter-intuitive half of D6 explicitly recorded as a deliberate, evidence-tested trade-off (spec's Deferred section); getting this test backward (asserting they're kept separate) would encode the wrong contract. See S1.

**T3: Two destinations that refer to the same open file are treated as one place**
- **Priority:** High
- **Test level:** Integration (real file required — see Q2)
- **Entry point:** governed by D6 (second stage), T1; motivating evidence at decision-log D6, F10
- **Gap type:** Untested (no file-identity mechanism exists in the source tree today)
- **Test approach:**
  - **Behavior:** two channels backed by two distinct stream objects that alias the same OS file (mirroring a shell's `2>&1`) are one destination for layout purposes.
  - **Stubs:** none — real `tmp_path` file, second stream via `os.fdopen(os.dup(fd))`.
  - **Input/Action:** write via a channel on the first handle, then a heading via a channel on the second.
  - **Expected output:** separation state carries across, as in T2.
- **Brittleness assessment:** Durable; depends on `os.dup` semantics being stable, which they are. Requires the `_MockedOStream.fileno()` prerequisite fix (Q1) to avoid false positives elsewhere in the suite once this mechanism exists.

**T4: `yuio.io.stdout` and `yuio.io.stderr` write to their own destinations, independent of the default channel**
- **Priority:** High
- **Test level:** Unit
- **Entry point:** governed by D5; existing plumbing at `yuio/io.py:4540-4545` (`_out_term`/`_err_term`), fixtures at `test/conftest.py:104-111`
- **Gap type:** Untested (fixtures exist, dormant)
- **Test approach:**
  - **Behavior:** `yuio.io.stdout.info(...)` and `yuio.io.stderr.info(...)` land on distinct buffers, and neither is the default channel's destination.
  - **Stubs:** existing `stdout`/`stderr` fixtures, first-accessed inside a controlled point (mirroring `test/test_io.py:33-53`'s pattern).
  - **Input/Action:** call `yuio.io.stdout.info("a")`, `yuio.io.stderr.info("b")`, `yuio.io.info("c")` (default channel).
  - **Expected output:** `stdout` buffer contains only "a", `stderr` buffer contains only "b", and the default-channel buffer contains only "c".
- **Brittleness assessment:** Durable; asserts the migration-table's core "added" row (D5) using plain content assertions.

**T5: A channel constructed with an explicit destination keeps it; the default channel re-resolves on each use**
- **Priority:** High
- **Test level:** Unit
- **Entry point:** governed by T1 ("resolution is late rather than cached"), D5, D9 step 3
- **Gap type:** Untested
- **Test approach:**
  - **Behavior:** rebinding the process's streams mid-run is followed by the default channel but not by a channel built from an explicit destination.
  - **Stubs:** two buffers; monkeypatch `sys.stderr` (or the equivalent seam the default channel resolves through) between two writes.
  - **Input/Action:** write via the default channel, rebind the underlying stream, write via the default channel again; separately, construct `MessageChannel(explicit_stream)`, rebind, write again.
  - **Expected output:** the default channel's second write follows the rebind; the explicit channel's second write does not.
- **Brittleness assessment:** Durable — this is the one sentence in T1 most likely to be silently gotten wrong (caching vs. late resolution), and it directly protects test/embedding patterns that rebind `sys.stdout`/`sys.stderr` (T1's own stated motivation).

**T6: An unnamed question uses the default channel's destination, not the terminal**

**Superseded** by [interactive-run-detection](../../interactive-run-detection.md). The behaviour under test is unreachable: a question is asked only where a run is one somebody is watching, which requires `sys.stderr` to be a terminal, so the default channel's destination cannot differ from the terminal at the moment a question is asked. `allow_redirected_input` does not ship, so the action this item describes cannot be written.

- **Priority:** High
- **Test level:** Unit
- **Entry point:** governed by D9 (primary path); requires the new class-local fixture from Q1
- **Gap type:** Untested (blocked by F20 today)
- **Test approach:**
  - **Behavior:** `ask()` with no `term=` writes its prompt to, and reads its answer from, the default channel's destination — which may differ from `yuio.term.get_tty()`.
  - **Stubs:** the default channel's destination is a plain non-tty buffer pair; a separate, independently tty-flagged buffer pair backs `yuio.term.get_tty()`.
  - **Input/Action:** call `yuio.io.ask("Q?", allow_redirected_input=True)` (or the non-interactive path if the default destination's input is also non-tty).
  - **Expected output:** prompt text appears only in the default-channel buffer; the terminal buffer is untouched.
- **Brittleness assessment:** Durable; this is the spec's headline behavior change (Outcome section) and was previously impossible to state as a test at all.

**T7: Naming an explicit terminal on a question reaches it regardless of channel redirection**

**Superseded** by [interactive-run-detection](../../interactive-run-detection.md). There is no terminal argument on a question, so there is nothing to name. The one documented use it was reached for, `term=yuio.term.get_tty()`, is now the `--interactive` flag, and the tests for that live with the flag.

- **Priority:** High
- **Test level:** Unit
- **Entry point:** governed by D9 (alternate flow "Forcing a question to reach a person"), D11
- **Gap type:** Untested
- **Test approach:**
  - **Behavior:** `ask("Q?", term=<terminal>)` writes/reads via the named terminal even when the default channel's destination is redirected elsewhere.
  - **Stubs:** same two-destination setup as T6.
  - **Input/Action:** `yuio.io.ask("Q?", term=terminal_fixture)`.
  - **Expected output:** prompt/answer on the terminal buffer; default-channel buffer untouched.
- **Brittleness assessment:** Durable; direct assertion of the documented escape hatch the author relied on when rejecting F4's alternative resolution.

**T8: The invisible-prompt trade-off — redirected destination, terminal-connected input**

**Superseded** by [interactive-run-detection](../../interactive-run-detection.md). The trade-off is gone rather than tested: a run whose output stream is not a terminal is not one somebody is watching, so the question is not asked, the input stream is left unread, and one line names the question, the value applied, and the reason. `--interactive` can still reach an invisible prompt, and the docs say so.

- **Priority:** High
- **Test level:** Unit
- **Entry point:** spec Edge Cases row "Destination is redirected but the input stream is still a terminal"; F4
- **Gap type:** Untested
- **Test approach:**
  - **Behavior:** when the default channel's destination is not a terminal but its paired input *is* a terminal, the question is still asked: the prompt is written to the redirected (invisible) destination while the answer is read from the terminal's input.
  - **Stubs:** default-channel destination = non-tty ostream + tty istream (asymmetric, same technique as `TestAskNonInteractive.term`).
  - **Input/Action:** `yuio.io.ask("Q?")`, feed a keystroke/line via the terminal-connected input.
  - **Expected output:** prompt text never appears on any terminal-visible buffer; the read still consumes input from the terminal side.
- **Brittleness assessment:** Durable; this exact scenario was independently raised by two reviewers (F4) as the sharpest, easiest-to-invert case in the whole feature, making it high value despite reading like an edge case.

**T9: `allow_redirected_input` gates whether a non-terminal input stream may answer a question**

**Superseded** by [interactive-run-detection](../../interactive-run-detection.md). `allow_redirected_input` does not ship, so there is no gate to test. A run whose input comes from a file or a pipe is not one somebody is watching: the question is not asked and the stream is not read, with no per-call opt-in that makes it one.

- **Priority:** High
- **Test level:** Unit
- **Entry point:** `yuio/io.py:1519-1538` (current entry point, no such argument exists yet); D10
- **Gap type:** Untested (argument does not exist in current code — confirmed via grep, no `redirected`/`allow_pipe` argument anywhere in `yuio/io.py`)
- **Test approach:**
  - **Behavior:** default (`False`) — a non-terminal input stream is refused, unattended default/failure applies, matching `TestAskNonInteractive`'s existing pattern (`test/test_io.py:1570-1586`). With `True` — a single line is read and validated from the stream, no rich prompt is offered.
  - **Stubs:** a plain, non-tty input stream (e.g. `io.StringIO("answer\n")`).
  - **Input/Action:** `yuio.io.ask("Q?")` vs. `yuio.io.ask("Q?", allow_redirected_input=True)`.
  - **Expected output:** first call uses the default/fails; second call returns the parsed line.
- **Brittleness assessment:** Durable; this is genuinely new public surface (D10) with zero current coverage by construction.

**T10: Detected CI suppresses secret prompts even when a terminal is physically reachable**
- **Priority:** High
- **Test level:** Unit
- **Entry point:** `yuio/term.py:554,569-570` (CI forcing); D15, F5's composition resolution
- **Gap type:** Untested (only existing CI test, `test/test_term.py:996`, covers color support, not prompt suppression)
- **Test approach:**
  - **Behavior:** with CI detected, a secret question does not reach a terminal even if one is reachable.
  - **Stubs:** monkeypatch `yuio.term._IN_CI` (already the established pattern) to simulate detection; a fully-reachable terminal fixture.
  - **Input/Action:** `yuio.io.ask("Password?", parser=Secret())` under detected CI.
  - **Expected output:** unattended default used, or failure if none — no prompt attempted, no terminal read.
  - Also assert **presence-based, not value-based** detection is preserved: setting the CI variable to a falsy string still suppresses (do not add a value-aware test — see S5).
- **Brittleness assessment:** Durable; F5 records this composition as previously unspecified and now settled — a direct regression target.

**T11: The backgrounded resume notice targets the terminal regardless of the question's own destination**
- **Priority:** High
- **Test level:** Unit
- **Entry point:** governed by D22; reuses `TestTaskBackground`'s fixture pattern (`test/test_io.py:3222-3227`)
- **Gap type:** Untested (zero coverage — confirmed via grep, no "resume" test exists)
- **Test approach:**
  - **Behavior:** when `_is_foreground` reports false and a question is about to be asked, the resume notice goes to the terminal even if the question's own destination is redirected elsewhere.
  - **Stubs:** monkeypatch `yuio.term._is_foreground` to `False`; default-channel destination redirected; separate terminal reachable.
  - **Input/Action:** trigger `ask()` while backgrounded.
  - **Expected output:** resume notice appears on the terminal buffer; the question's own prompt (once resumed) still follows its own destination per T6/T7.
- **Brittleness assessment:** Durable; reuses a proven fixture pattern at near-zero added harness cost.

**T12: A skipped question always reports itself — content and destination**
- **Priority:** High
- **Test level:** Unit
- **Entry point:** `yuio/io.py:1531-1537` (current silent-default path); D19, F32
- **Gap type:** Partially tested — `TestAskNonInteractive` (`test/test_io.py:1570-1586`) already asserts the *returned value* for each skip path; none assert the report line.
- **Test approach:**
  - **Behavior:** every skip path (non-interactive default destination, EOF, detected CI, half-open terminal) produces exactly one line at default verbosity naming the question, the value used, and the reason, written to the channel's own destination.
  - **Stubs:** parametrize over the four skip conditions, reusing existing fixture patterns for each.
  - **Input/Action:** call `ask()` under each condition.
  - **Expected output:** one line appears on the channel's destination containing the question text, the chosen value, and a recognizable reason string; nothing appears on any other destination.
- **Brittleness assessment:** Durable if the assertion checks for substrings/presence rather than pinning exact wording; avoid a full-text snapshot given this message is easy to reword.

**T13: Child process receives the terminal on all three streams, including its own error output**
- **Priority:** High
- **Test level:** Unit (mock the subprocess call)
- **Entry point:** `yuio/io.py:2019-2024` (edit path, currently pins only stdin/stdout) and the shell-out path at `yuio/io.py:2201-2206`; D16
- **Gap type:** Untested (the behavior doesn't exist in source yet; existing `TestEditUnix`/`TestEditWindows` never inspect which streams the child receives)
- **Test approach:**
  - **Behavior:** the launched child's stdin, stdout, *and* stderr all point at the terminal.
  - **Stubs:** mock `subprocess.run`, capturing its keyword arguments (an outgoing-command assertion — legitimate because D16's entire content is "which fd argument is passed," not an implementation detail).
  - **Input/Action:** call `yuio.io.edit(...)` (and separately the shell-out path).
  - **Expected output:** the call includes a `stderr=` argument equal to the terminal's ostream fd, alongside the existing `stdin=`/`stdout=` arguments.
- **Brittleness assessment:** Low risk if the assertion checks only the three stream-fd keyword arguments and not the full call signature (avoids over-specifying `shell=`, `args=`, etc., which are unrelated to D16). Do **not** attempt to verify this via captured *content* through `_MockedOStream` — its `fileno()` stub (Q1) returns the real process's fd 1/0, so a real subprocess would bypass the Python-level buffer entirely; this is why the mock-argument approach is recommended over a content-based one.

**BUG-A3 regression test: theme argument is honored, not silently discarded**
- **Priority:** High
- **Test level:** Unit
- **Entry point:** `yuio/io.py:725`; `docs/plans/yuio-io-source-bugs.md` BUG-A3, which explicitly flags this as untested
- **Gap type:** Untested (confirmed — only `yuio.io.setup(theme=...)` is exercised in `test/test_io.py:62,77,82`; no test passes `theme=` to `raw`, a message method, or a channel)
- **Test approach:**
  - **Behavior:** `MessageChannel(theme=t).make_repr_context().theme is t`.
  - **Stubs:** existing `theme` fixture.
  - **Input/Action:** construct a channel with an explicit theme and read it back via `make_repr_context()`.
  - **Expected output:** the theme object is the one supplied, not the global default.
- **Brittleness assessment:** Durable; write it against the channel-level API (survives D4/D25 unchanged) rather than the module-level factory D25 removes (see Q5).

**T14: Two distinct in-memory buffers with no comparable identity are always separate destinations**
- **Priority:** Medium
- **Test level:** Unit
- **Entry point:** T1 (third stage), F11
- **Gap type:** Untested as an explicit multi-destination assertion (the single-destination pattern is demonstrated at `test/test_io.py:29-53`, but no test currently asserts *independence* between two simultaneous non-comparable buffers)
- **Test approach:**
  - **Behavior:** two channels on unrelated `io.StringIO` buffers never share heading-separation or suspension state.
  - **Stubs:** two plain, non-tty buffers.
  - **Input/Action:** write to one, then a heading to the other.
  - **Expected output:** no separator bleed across them.
- **Brittleness assessment:** Durable; can be written as the negative counterpart of T1/T2, reusing the same fixtures — low added cost.

**T15: End-of-input does not fall back to the terminal, on the first read or during a validation retry**

**Superseded** by [interactive-run-detection](../../interactive-run-detection.md) in its stated form: `allow_redirected_input` does not ship, so a redirected input stream is never read and cannot run out. The surviving behaviour is a question that was asked and then ran out of input, which reports `the input stream ran out` and applies the same `default`; that is tested with the skip notice.

- **Priority:** Medium
- **Test level:** Unit
- **Entry point:** governed by D13; F26, F27 (previously-unstated exit conditions)
- **Gap type:** Untested
- **Test approach:**
  - **Behavior:** an exhausted redirected input stream (empty, or exhausted mid-retry after an invalid answer) never causes a fall-back read from a separately reachable terminal.
  - **Stubs:** redirected input stream that raises/returns EOF at the tested point; separate reachable terminal fixture.
  - **Input/Action:** `ask(..., allow_redirected_input=True)` with (a) an empty stream and (b) a stream exhausted after one invalid line.
  - **Expected output:** default/failure in both cases; terminal buffer untouched.
- **Brittleness assessment:** Durable; closes two explicitly-named ambiguities (F26, F27) with one parametrized test.

**T16: Secret prompts still target the terminal by default even when the default channel is redirected**

**Superseded** by [interactive-run-detection](../../interactive-run-detection.md). The secret targeting rule is gone: a secret question is asked wherever every other question is asked, and a redirected default channel means nobody is watching, so no question is asked at all. What a secret question still does differently is withhold the applied value from the skip notice.

- **Priority:** Medium
- **Test level:** Unit
- **Entry point:** governed by D12, composed with D9's new routing
- **Gap type:** Partially tested — existing `test_secret*` tests (`test/test_io.py:866` onward) verify terminal-targeting under the old always-terminal model; the "channel redirected, terminal separately reachable" combination is new.
- **Test approach:**
  - **Behavior:** `ask("Password?", parser=Secret())` with no `term=` still reaches the terminal, not the redirected default-channel destination.
  - **Stubs:** two-destination setup as in T6.
  - **Input/Action:** secret `ask()` call, no explicit terminal named.
  - **Expected output:** prompt/answer on the terminal buffer.
- **Brittleness assessment:** Durable; low incremental cost given the fixture already exists for T6.

**T17: Half-open terminal fails a question's input requirement**
- **Priority:** Medium
- **Test level:** Unit
- **Entry point:** `yuio/term.py:562-563,684-689`; D12, F7
- **Gap type:** Partially tested — existing `termios`-exception-based secret tests cover a different failure mode (F7's refuted crash claim); no test constructs a `Term` with `ostream_is_tty=True, istream_is_tty=False` (or the reverse) directly.
- **Test approach:**
  - **Behavior:** a terminal writable but not readable (or the reverse) does not satisfy a question's input requirement; a secret prompt takes the warned-fallback path.
  - **Stubs:** asymmetric `Term`, same technique as `TestAskNonInteractive.term`.
  - **Input/Action:** non-secret and secret `ask()` calls against the asymmetric terminal.
  - **Expected output:** non-secret — unattended default; secret — warning then read from the ordinary destination, unencoded.
- **Brittleness assessment:** Durable; no new harness needed, just a new `Term` configuration.

**T18: The plain prompt lists valid choices when the rich selection prompt is unavailable**
- **Priority:** Medium
- **Test level:** Unit
- **Entry point:** `yuio/io.py:1609-1622` (existing plain-prompt composition); `yuio/parse.py:2306` (`_EnumBase`); D20, F38
- **Gap type:** Untested (confirmed — no enum/choice parser is exercised through `ask()` anywhere in `test/test_io.py`, in either the rich or plain path)
- **Test approach:**
  - **Behavior:** when a rich prompt degrades to the plain line prompt, the valid choices appear in the prompt text.
  - **Stubs:** existing `TestAskNoColor.term` fixture (colour disabled, forces the plain path) plus an enum-backed parser.
  - **Input/Action:** `ask("Q?", parser=<enum parser>)` under no-color.
  - **Expected output:** prompt text lists the valid choice values.
- **Brittleness assessment:** Durable; matches an accessibility-driven, explicitly reviewed commitment (F38) with no current coverage in either prompt style.

**T19: Child launch fails with a clear error when the terminal's streams are unusable**
- **Priority:** Medium
- **Test level:** Unit
- **Entry point:** `yuio/io.py:2019-2024`; spec Edge Cases row, F7
- **Gap type:** Untested
- **Test approach:**
  - **Behavior:** if `.fileno()` on the terminal's streams raises/is invalid at launch time, the failure surfaces as a named `UserIoError`-style condition, not a raw low-level exception.
  - **Stubs:** a stream whose `.fileno()` raises.
  - **Input/Action:** `yuio.io.edit(...)` against that terminal.
  - **Expected output:** the library's own error type, naming the condition.
- **Brittleness assessment:** Durable; cheap, and the deployment shapes named in F7 (containers, mismatched service-unit streams) are plausible production triggers.

**T20: Explicit colour on a non-terminal destination uses the right depth and theme**
- **Priority:** Medium
- **Test level:** Unit
- **Entry point:** `yuio/term.py:557-560,535`; D3, F15
- **Gap type:** Untested as a combined scenario (individual pieces — global depth, probed theme — exist separately in source but F15 found the three-way interaction previously contradictory)
- **Test approach:**
  - **Behavior:** with colour explicitly forced and the destination a file, colour depth comes from the globally resolved value, theme comes from the probed terminal theme when one exists (else a defined default), and unicode support still comes from the destination's own encoding.
  - **Stubs:** a non-tty file-like destination; a reachable terminal with a probed theme (one test) and no reachable terminal at all (a second test).
  - **Input/Action:** construct a channel with the forced-colour destination in each scenario, write a message.
  - **Expected output:** rendered colour codes match the globally resolved depth in both cases; theme content matches the probed theme in the first, the default theme in the second.
- **Brittleness assessment:** Durable; no new harness needed.

**T21: A closed destination raises on write; a reader-gone destination stops silently**
- **Priority:** Medium
- **Test level:** Unit
- **Entry point:** spec Edge Cases rows (split by F16)
- **Gap type:** Untested (F16 specifically records that the original draft conflated these two with opposite correct answers — a real regression risk)
- **Test approach:**
  - **Behavior:** a destination the program itself closed surfaces the write error to the caller; a destination whose reader went away (`BrokenPipeError`) stops further writes silently, and other destinations continue normally.
  - **Stubs:** a stream stub whose `.write()` raises `ValueError`/`OSError` ("closed") in one test and `BrokenPipeError` in another; a second, unrelated destination present in both to assert non-interference.
  - **Input/Action:** write to the failing destination, then to the unrelated one.
  - **Expected output:** first case raises to the caller; second case does not raise, and the unrelated destination's write still succeeds.
- **Brittleness assessment:** Durable; directly encodes the specific split F16 made, guarding against regressing to either wrong answer.

**BUG-A1/BUG-A2 regression tests: string conversion has no thread/signal side effects, and D26's "no capabilities without import" contract**
- **Priority:** Medium
- **Test level:** Unit (interim fix) and process-isolated Integration (D26 contract)
- **Entry point:** `yuio/string.py:3056-3058`; D26
- **Gap type:** Untested today (bug doc's reproduction is verified but not committed as a test)
- **Test approach:**
  - **Behavior 1 (interim, if the bug fix ships before this feature):** `str()` on a lazily-formatted value from a worker thread does not raise, and does not leave a new thread or a replaced `SIGCONT` handler behind on the main thread — the bug doc's own reproduction, committed as a test.
  - **Behavior 2 (D26, once the channels feature lands):** a fresh subprocess that imports `yuio.string` but never `yuio.io` renders a lazily-formatted value with no capabilities (fallback formatting), and does not start a thread or install a signal handler.
  - **Stubs:** none for Behavior 1 (thread pool + signal/thread introspection); Behavior 2 needs a real subprocess (`subprocess.run([sys.executable, "-c", ...])`) for import isolation, since any prior `yuio.io` import in the same test session invalidates the premise.
  - **Expected output:** no exception, no new thread, unchanged `SIGCONT` disposition (Behavior 1); capability-free rendering with no thread/handler side effects (Behavior 2).
- **Brittleness assessment:** Durable; Behavior 2 must run as a genuinely separate process, not merely a fresh import inside the same pytest session, or the test will pass for the wrong reason.

## Deferred / Skipped Tests

**S1: Two different physical terminals kept as separate destinations**
- **Entry point:** would-be entry point governed by D6
- **Reason:** the spec explicitly defers this (Deferred (YAGNI) → "Distinguishing two different terminals as separate destinations"), and T2 above tests the *opposite*, committed behavior. Writing a test asserting separation here would encode a contract the feature does not make. Reopen when the spec's own trigger fires (a report of incorrect layout across two real terminals, or a multi-console platform).

**S2: Per-channel colour overrides**
- **Entry point:** none — no such argument exists or is planned
- **Reason:** explicitly deferred in the spec; no code path to test. Reopen per the spec's own trigger.

**S3: A tri-state prompt-policy argument**

**Superseded** by [interactive-run-detection](../../interactive-run-detection.md). Neither the boolean nor the terminal argument ships. The policy is process-wide and lives on `--interactive` / `--no-interactive`, and a tri-state `true|false|force` was considered there and dropped: under "the override only overrides inference", `true` and `force` name the same behaviour.

- **Entry point:** none — `allow_redirected_input` is the only new boolean (D10)
- **Reason:** explicitly deferred (replaced by the boolean plus the `term=` argument). Reopen per the spec's own trigger.

**S4: Setup retargeting the default channel mid-run**
- **Entry point:** `yuio/io.py:4609` (`setup()`)
- **Reason:** explicitly deferred (D2/D13 in team-findings F13); no caller retargets the default destination today and the spec states this is not supported. A test would exercise a path the feature does not commit to.

**S5: Value-aware CI detection**
- **Entry point:** `yuio/term.py:456-467`
- **Reason:** explicitly deferred (F17); T10 above must assert presence-based detection only. A test asserting that `CI=false` is treated as "not CI" would contradict the spec's stated, deliberately preserved behavior.

**S6: Wiring up `MessageChannel._update_kwargs`**
- **Entry point:** `yuio/io.py:2275-2282`; BUG-A4
- **Reason:** the bug report's own recommended fix is deletion, not activation — there is no committed behavior to protect with a test. A test that calls the dead hook and asserts it fires would test code the fix is about to remove.

**S7: BUG-A6/A7/A8/A9 (P3 structural cleanups)**
- **Entry point:** `yuio/widget.py:4862-4907`; `yuio/theme.py:1780-1781,1011-1029`; `yuio/term.py:487-512`
- **Reason:** each is explicitly marked "no user-visible symptom" / "pure refactor, no behavior change" in the bug report itself. No observable outcome to assert; recommending tests here would be coverage-metric chasing against code with no behavioral commitment to verify.

## Coverage Estimate

After the High and Medium findings above land, every committed behavior named in the spec's Primary Flow, Alternate Flows and States, and Edge Cases and Failure Modes table has at least one test, at the level appropriate to it (unit for destination/routing logic, one integration test for file identity, mocked-subprocess for D16). The two Low items (existing `test_no_default`/secret-terminal-targeting tests) are migration-safety checks rather than new coverage and are expected to keep passing unmodified. The seven Skipped items are deliberate: six mirror the spec's own Deferred (YAGNI) section or a bug report's own "delete, don't wire up" recommendation, and writing tests for them would assert behavior the feature does not commit to. Remaining risk after this plan is concentrated in exact wording of user-facing messages (the skip report, T12) — deliberately tested by substring/presence rather than full-text snapshot to avoid brittleness on routine copy edits — and in whatever the implementation chooses for the default channel's precise resolution mechanism (object identity with `yuio.io.stderr` vs. a separate late-resolving object), which the spec leaves as an internal-mechanics choice (consistent with D17) and which this plan tests at the behavioral level (T5) rather than the identity level.
