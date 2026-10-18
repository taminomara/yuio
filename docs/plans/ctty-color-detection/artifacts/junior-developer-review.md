# Junior-Developer Review: colour detection keyed on the controlling terminal (`a8f5b62..HEAD`)

## Scope

Commit range `a8f5b62..HEAD` on `feat/term-theme-policy-split` (12 commits, 981419f..af88ec4), limited to:
`.agents/skills/yuio/references/app-cli.md`, `.agents/skills/yuio/references/io-output.md`, `CHANGELOG.md`,
`docs/source/by_example/dbg.rst`, `test/conftest.py`, `test/test_conftest.py`, `test/test_dbg.py`, `test/test_io.py`,
`test/test_term.py`, `yuio/dbg.py`, `yuio/io.py`, `yuio/term.py`.

Context read but not reviewed: `docs/plans/ctty-color-detection/implementation-plan.md` (Design section, D1-D13, Review
Focus), `CLAUDE.md`, `docs/source/_tapes/*.tape`, `yuio/widget.py` call sites. Size calibration: medium. Decisions the
plan already records (D1-D13) are not raised again as decisions. The findings below question only the premises those
decisions rest on without showing evidence, or places where the code does not match what a decision says.

## Plain-Language Restatement

Before: Yuio coloured any stream that "looked like a terminal" according to `TERM`. After: when you ask Yuio to
detect colour (`color_support=None`), it reads `NO_COLOR`/`FORCE_COLOR` first. It then applies `TERM` only if the stream
is the terminal the process was launched from (the controlling terminal). Any other terminal, pipe or file gets no
colour unless you force it with `True`, which reads `TERM` (or the CI vendor's level) on any stream. The default for a
stream you build yourself is still "no colour". `yuio.io` now just hands its `--color` value straight to this function
and lets you read it back with `get_color_setting()`. `get_tty()` no longer treats stdin/stderr as the terminal when
`/dev/tty` cannot be opened. `COLUMNS`/`LINES` now only override the size of the controlling terminal. On Windows, the
console mode switches act on the handle you pass instead of a global. Two helpers `yuio.io` used (`same_device`,
`is_foreground`) become public.

The restatement was easy to write, which is a good sign. The one place it got awkward is "None means detect, but the
default `ColorSupport.NONE` means no colour" (JD-003).

## Question Log

### Who and Why

- **Q1 [Answered]:** Why change detection now? - The author's notes in the working tree and the review conversation of
  2026-10-13 (plan, "The author's notes in the working tree" and "Spec: none on disk"). Branch context names the author's
  concern: env-var detection mixed with `isatty` was unintuitive.
- **Q2 [Answered]:** Who uses `color_support=None`? - `yuio.io` for the standard streams (`yuio/io.py:796-802`) and
  anyone who opts in on `get_term_from_stream` / `MessageChannel.from_stream` (`yuio/term.py:573`, `yuio/io.py:3194`).
- **Q3 [Assumed]:** Who launches a Yuio program with a terminal on stdout/stderr that is *not* its controlling terminal?
  The plan names only `setsid`/`start_new_session=True` (plan, Review Focus 1). I assume other launchers exist that give
  a child a fresh pseudo-terminal without making it the controlling terminal. pre-commit's colour mode is one I know of.
  If no such launcher matters to users, JD-001 drops to Polish.

### What and Scope

- **Q4 [Answered]:** What is the two-sentence version? - See restatement; matches plan "Goal".
- **Q5 [Answered]:** What is out of scope? - `yuio/widget.py`, `yuio/string.py`, `yuio/theme.py` (plan, "Global
  Constraints" and "File Structure").
- **Q6 [Answered]:** What is "done"? - Per-task gates plus `poe lint`, `poe test-all`, `poe doc` (plan, "Global
  Constraints"; Task 8). Windows is deferred to CI (branch context).

### Assumptions and Evidence

- **Q7 [Open]:** What is the evidence that a terminal which is not the controlling terminal should be treated as
  "someone else's"? - D3 says "nothing says where its stderr and `TERM` came from", but gives no example beyond
  `setsid`. Drives JD-001.
- **Q8 [Open]:** What is the evidence that `COLUMNS`/`LINES` "describe the controlling terminal"? - `yuio/term.py:407-408`
  and `CHANGELOG.md:213-215` state it, but no source is cited. Python's own `shutil.get_terminal_size` treats `COLUMNS`
  as an override regardless of the stream. Drives JD-002.
- **Q9 [Assumed]:** Does the docs-recording tape (`docs/source/_tapes/demo.tape:6`, `export COLUMNS=68`) still pin the
  width? - Assumed yes: VHS runs the shell on a pseudo-terminal that becomes the shell's controlling terminal, so the
  demo's streams are the controlling terminal. If VHS does not set a controlling terminal, the recorded demo gets wider
  and JD-002 becomes Muddies artifact.
- **Q10 [Open]:** On Windows, should `same_device` treat `NUL` and the console as one device? - The change itself says
  `isatty()` is "too loose" on Windows (`yuio/term.py:1121-1122`), but `same_device`, now public, still falls back to
  `isatty()` (`yuio/term.py:466`). Drives JD-005.

### Prior Art, Specialist Domains, Done and Exit

- **Q11 [Answered]:** Does the change follow CLAUDE.md comment etiquette? - Code comments do; four public docstrings
  do not (JD-006).
- **Q12 [Open]:** Is `_has_console_window` meant to stay private? The plan's goal says "Every device fact `yuio.io`
  needs from `yuio.term` is public". - D11 names it private, so the goal sentence and D11 disagree. Drives JD-004.
- **Q13 [Answered]:** Is there a rollback story? - The change is unreleased (CHANGELOG entries are under the unreleased
  section; `v2.5.1` had `allow_env_overrides`, `git show v2.5.1:yuio/term.py:515`), so rollback is a revert.
- **Q14 [Answered]:** Is a specialist needed? - No new specialist surface beyond what the plan already defers (Windows
  CI). See Protocol 5.

### Naming

- **Q15 [Open]:** Will readers tell `color_support=None` (detect) apart from `color_support=ColorSupport.NONE` (no
  colour, and the default)? - Drives JD-003.

## Assumptions

- The plan's Design section (D1-D13) is the agreed intent. I did not argue against the decisions, only their unstated
  premises.
- I read the Windows branches but did not run them (no Windows host). Findings that touch them carry an `Unverified:`
  line.
- I did not run pre-commit or VHS. JD-001 and Q9 rest on my knowledge of how those tools set up terminals.
- `yuio/string.py` and `yuio/theme.py` working-tree changes are outside the change and were ignored.

## Open Questions

**OQ1: Which launchers give a Yuio program a terminal that is not its controlling terminal, and is "plain" the right
answer for them?**
- **Why it matters:** decides whether JD-001 is a known trade-off (document it) or a regression users will hit.
- **Findings affected:** JD-001
- **How to resolve:** author; quick check with a pre-commit hook (`pre-commit run --color=always`) that prints through
  `yuio.io`.

**OQ2: Is there a source for "`COLUMNS` and `LINES` describe the controlling terminal"?**
- **Why it matters:** if users export `COLUMNS` to pin width for pipes or CI, the change ignores it without warning.
- **Findings affected:** JD-002
- **How to resolve:** author; compare with `shutil.get_terminal_size` and GNU `ls -C` behaviour.

**OQ3: Should `None` vs `ColorSupport.NONE` be made harder to confuse?**
- **Why it matters:** the two spellings mean opposite things on the same parameter.
- **Findings affected:** JD-003
- **How to resolve:** author (API naming decision).

**OQ4: Is `_has_console_window` intentionally a private fact `yuio.io` depends on?**
- **Why it matters:** it contradicts the plan's goal sentence and the author's stated concern. It also duplicates
  `is_foreground` on Windows.
- **Findings affected:** JD-004, JD-008
- **How to resolve:** author.

**OQ5: Should public `same_device` exclude `NUL` on Windows the way `_is_ctty` does?**
- **Why it matters:** the public docstring promises "one open file".
- **Findings affected:** JD-005
- **How to resolve:** author; Windows CI run of `same_device(open(os.devnull, "w"), sys.stderr)` with stderr on a
  console.

## Summary

Reviewed the 12-file `a8f5b62..HEAD` change that keys colour detection on the controlling terminal. It is mostly clear,
well tested, and follows its plan closely. The open questions cover two premises the plan states without evidence
(non-controlling terminals are "foreign"; `COLUMNS` belongs to the controlling terminal), one confusing `None`/`NONE`
spelling, and public contracts that the code does not quite meet.

| Severity          | Count |
|-------------------|-------|
| Blocks decision   | 0     |
| Muddies artifact  | 0     |
| Worth clarifying  | 5     |
| Polish            | 2     |

YAGNI candidates (advisory, not counted above): 3 (JD-008, JD-009, JD-010)

Open Questions: 5
Specialist handoffs: 0

Full review written to: /home/tami/p/yuio/docs/plans/ctty-color-detection/artifacts/junior-developer-review.md

## Findings

### Protocol 1 - Clarifying-Question Sweep

The questions are in the log above. The findings they surfaced are filed under the protocols below.

### Protocol 2 - Hidden-Assumption Audit

**JD-001: "A terminal that is not the controlling terminal is not ours" has one example and a likely counterexample**
- **Protocol:** Hidden-Assumption Audit
- **Location:** `yuio/term.py:597-601` (docstring), `yuio/term.py:631-636` (the `elif is_ctty or color_support is True`
  branch); `CHANGELOG.md:34-41`
- **Evidence:** `"otherwise the level TERM and COLORTERM describe is applied if the stream is the controlling terminal;
  another terminal, a pipe or a file is plain."` CHANGELOG: `"a standard stream on another terminal, or in a program
  with no controlling terminal (one started through setsid), prints plain until you pass --color."`
- **What the artifact assumes:** that a terminal on stdout/stderr which is not the controlling terminal was not meant
  for this program, so `TERM` should not apply. The only case named (plan D3, Review Focus 1) is `setsid`.
- **Why this matters (in plain terms):** some tools deliberately give a child a fresh pseudo-terminal on stdout/stderr
  *so that it colours*, without making it the controlling terminal. pre-commit does this when its own output is
  coloured: it opens a pty and passes it as the hook's stdout/stderr, with no `setsid`. A Yuio-based hook under
  pre-commit used to be coloured by `TERM` and will now print plain. Users can fix it with `FORCE_COLOR` / `--color`,
  but the CHANGELOG describes the plain case as "another terminal" or "setsid", which a hook author would not recognise.
- **Related questions:** Q3 (assumed), Q7 / OQ1 (open). If no such launcher matters, this drops to Polish. If one does,
  the CHANGELOG entry needs to name the case, or detection needs to reconsider "a tty whose `TERM` came with it".
- **Standard or precedent:** plan D3.
- **Specialist to consult:** N/A
- **Severity:** Worth clarifying
- **Suggested next step:** answer OQ1. If confirmed, name the "tool-provided pseudo-terminal" case in the CHANGELOG
  entry and the `get_term_from_stream` docstring.
- Unverified: could not inspect pre-commit's runtime behaviour, because pre-commit is not run in this review; the claim
  rests on its `Pty` helper as I recall it.

**JD-002: `COLUMNS`/`LINES` are assumed to describe only the controlling terminal; the common use is a width override**
- **Protocol:** Hidden-Assumption Audit
- **Location:** `yuio/term.py:405-428` (`get_tty_size`), `CHANGELOG.md:213-215`, `CHANGELOG.md:541`
- **Evidence:** `"COLUMNS and LINES describe the controlling terminal, so they override the measured width and height
  only for it."` and `if stream is not None and _is_ctty(stream):`
- **What the artifact assumes:** that an exported `COLUMNS` reports the controlling terminal's size. No source is
  cited. Prior art points the other way: Python's `shutil.get_terminal_size` reads `COLUMNS` first for any output, and
  people export `COLUMNS=...` in CI precisely to pin width where there is no terminal at all.
- **Why this matters (in plain terms):** in a CI job (no controlling terminal), `get_tty_size()` and
  `get_tty_size(stream)` now ignore an exported `COLUMNS` and return the fallback. Yuio's own output is unaffected,
  because pipes are not wrapped (`yuio/io.py:3097-3100`). The impact lands on user code that follows the CHANGELOG
  advice to size a `ReprContext` with `get_tty_size(stream).columns` (`CHANGELOG.md`, migration row for
  `ReprContext`). The docs-demo tape also relies on `export COLUMNS=68` (`docs/source/_tapes/demo.tape:6`). That keeps
  working only if the recorder's pty is the controlling terminal (Q9).
- **Related questions:** Q8 / OQ2 (open). If the team has evidence that `COLUMNS` is only ever inherited from a shell,
  this is Polish. Q9 (assumed).
- **Standard or precedent:** plan D10; same-ecosystem precedent `shutil.get_terminal_size`.
- **Specialist to consult:** N/A
- **Severity:** Worth clarifying
- **Suggested next step:** answer OQ2. If the behaviour stays, cite the reasoning in the CHANGELOG entry and add
  "setting `COLUMNS` in CI no longer works; pass `fallback=`" to the migration row.

### Protocol 3 - Evidence-and-Reasoning Check

> **Protocol 3 - Evidence-and-Reasoning Check:** No proven issue beyond JD-001 and JD-002, which are both uncited claims
> and are filed under Protocol 2. Checked: every "describes", "usually" and "as before" claim in the new docstrings and
> CHANGELOG entries. The "as before" in `CHANGELOG.md:38` is relative to the standard streams in v2.5.1 and holds. The
> "This matches Node's supports-color" justification appears only in the plan, not the code. The "usually ends up on
> the controlling terminal" sentence is filed as JD-006.

### Protocol 4 - Standards and Conventions Conflict Check

**JD-004: `yuio.io` still depends on a private device fact, contrary to the plan's own goal and the author's concern**
- **Protocol:** Standards & Conventions Conflict
- **Location:** `yuio/io.py:2112`; `yuio/term.py:971`, `yuio/term.py:1116-1118`, `yuio/term.py:1226`;
  `test/test_term.py:477-480`
- **Evidence:** `return yuio.term._has_console_window()`; the test pins
  `private == {"may_stop_on", "pause", "has_console_window"}`. Plan goal: "Every device fact `yuio.io` needs from
  `yuio.term` is public". On Windows, `_has_console_window()` has the same body as `is_foreground(stream)`: both call
  `GetConsoleWindow` and `IsWindowVisible` (`yuio/term.py:1111-1118`).
- **What the artifact leaves unclear:** whether "console window exists" is a device fact or a process-control helper.
  If it is a device fact, the goal says it should be public. If it is a helper, the goal sentence and D11 disagree. The
  branch context lists "io reaching into term internals that users cannot reach" as the author's concern, and this
  change adds a new case of exactly that.
- **Why this matters (in plain terms):** a reader who trusts the goal sentence will be surprised. A user who wants to
  copy the Windows check in `yuio.io.interactive()` cannot.
- **Related questions:** Q12 / OQ4 (open). If it is private by design, fix the goal wording. If not, publish it or
  reuse `is_foreground`.
- **Standard or precedent:** plan Goal vs plan D11; branch context "author's stated concerns".
- **Specialist to consult:** N/A
- **Severity:** Worth clarifying
- **Suggested next step:** answer OQ4; see JD-008 for the simpler form.

**JD-006: New docstrings carry caller rationale and implementation detail (CLAUDE.md comment etiquette 1 and 3)**
- **Protocol:** Standards & Conventions Conflict
- **Location:** `yuio/term.py:446-449` (`same_device`), `yuio/term.py:513-514` (`detect_ci_color_support`),
  `yuio/term.py:594-596` (`get_term_from_stream`), `yuio/term.py:955-965`, `1100-1110`, `1213-1223` (`is_foreground`
  docstring copied three times)
- **Evidence:**
  - `same_device`: `"Check whether two streams are one open file: the terminal that shows a prompt is the one that
    reads the answer, or a stream reaches the terminal tasks are drawn on."` The second half describes how `yuio.io`
    uses the function, not what it returns.
  - `detect_ci_color_support`: `"This is the level forced color gets in a CI run, where the standard streams are pipes
    and nothing else describes them."` This describes a caller, and it is not quite true. Forced colour gets
    `max(level, ANSI)` (`yuio/term.py:637-638`), so a bare-`CI` run gets ANSI, not this function's `NONE`.
  - `get_term_from_stream`: `"Output forced through a pager or into a file usually ends up on the controlling terminal
    anyway"`. This is a design justification (plan D3), not part of the contract.
  - `is_foreground`: three identical docstrings, each mentioning Windows.
- **What the artifact does:** CLAUDE.md "Comment etiquette" item 1 says implementation details belong in code comments,
  not docstrings. Item 3 says no decisions. These public docstrings now explain callers and decisions.
- **Why this matters (in plain terms):** public docs that describe `yuio.io`'s internals go stale when `yuio.io`
  changes, and the CI sentence already misleads. Three copies of one docstring will drift apart.
- **Related questions:** Q11 (answered: CLAUDE.md).
- **Standard or precedent:** `CLAUDE.md`, "Comment etiquette" items 1 and 3.
- **Specialist to consult:** N/A
- **Severity:** Polish
- **Suggested next step:** cut the caller clauses from `same_device` and `detect_ci_color_support`, and drop the pager
  sentence. Consider defining `is_foreground`'s docstring once, for example via a shared `__doc__` assignment.

### Protocol 5 - Specialist-Domain Boundary Check

> **Protocol 5 - Specialist-Domain Boundary:** No new handoff. Checked: the Windows console-mode changes
> (`yuio/term.py:1137-1210`). Per-handle `GetConsoleMode`/`SetConsoleMode` now run on every `get_term_from_stream`
> call, without the old cache guarded by `_LOCK`. The worst case I can see is a redundant mode write, and the branch
> context already defers Windows checks to CI. The pseudo-terminal test harness (`test/conftest.py:528-604`) is
> POSIX-only, and every caller is marked `linux`/`darwin`. No security, deployment or accessibility surface is touched.

### Protocol 6 - Scope and Definition-of-Done Check

**JD-005: Public `same_device` promises "one open file" but its Windows fallback accepts any two `isatty()` handles**
- **Protocol:** Scope & Definition-of-Done
- **Location:** `yuio/term.py:444-468`; contrast `yuio/term.py:1120-1127`; `CHANGELOG.md:495`
- **Evidence:** docstring `"Check whether two streams are one open file"`; fallback
  `return a.isatty() and b.isatty()`. The same change's `_is_ctty` comment: `"isatty is also true for NUL"`.
- **What the artifact leaves unclear:** making `_same_device` public turns its Windows behaviour into a contract. On
  Windows, `NUL` has zero device/inode like a console and `isatty()` is true for it. So
  `same_device(nul_stream, console_stream)` returns `True`. The change knew `isatty()` was too loose there (D2) and
  fixed it for `_is_ctty`, but not for the function it is making public.
- **Why this matters (in plain terms):** callers outside Yuio will read the docstring and trust it. A stream sent to
  `NUL` would be reported as reaching the console.
- **Related questions:** Q10 / OQ5 (open). If this is accepted as a Windows limitation, document it. Otherwise reuse
  the `GetConsoleMode` check.
- **Standard or precedent:** plan D2 (same change).
- **Specialist to consult:** N/A
- **Severity:** Worth clarifying
- **Suggested next step:** answer OQ5. At minimum, note the Windows behaviour in the docstring.
- Unverified: could not inspect Windows `os.fstat`/`isatty` results for `NUL`, because no Windows host is available;
  the claim rests on the change's own comment at `yuio/term.py:1121-1122`.

### Protocol 7 - YAGNI Evidence Sweep

These items were checked and pass: `get_color_setting()` (author-described need; the only way to follow `--color` on a
terminal you build yourself), public `same_device`/`is_foreground` (author's stated concern), `_is_ctty` (the core
fact), `mock_term_io(o_ctty=)` (used by `test_the_table` and others), and the removal of `get_tty_ostream`,
`get_tty_istream` and `stream_is_unicode`.

**JD-008: `_has_console_window` duplicates Windows `is_foreground`**
- **Protocol:** YAGNI Evidence Sweep
- **Category:** YAGNI candidate - simpler-version available
- **Recommended resolution:** Replace with simpler version: `_console_is_attached` returns
  `os.name != "nt" or yuio.term.is_foreground(None)` (the shape before the change, now using a public name), or
  document `is_foreground(None)` as the console check.
- **Location:** `yuio/term.py:971-972`, `1116-1118`, `1226-1227`; `yuio/io.py:2112`
- **Evidence:** on Windows the body is identical to `is_foreground`, minus the ignored argument.
- **(a) Evidence type:** existing code path (the question `yuio.io` asks). This passes for the *need* but fails for a
  *second function*. **(b) Anti-pattern:** a strictly simpler form satisfies the same evidence; three platform copies
  for one answer. **(c) Simpler form:** above.
- **Related questions:** OQ4.
- **Severity:** advisory (YAGNI)

**JD-009: `run_on_a_terminal(extra_env=...)` has no caller**
- **Protocol:** YAGNI Evidence Sweep
- **Category:** YAGNI candidate - named anti-pattern: speculative configuration knob
- **Recommended resolution:** Move to Deferred (YAGNI) with reopen trigger: the first test that needs a different
  environment on the pseudo-terminal.
- **Location:** `test/conftest.py:574`, `test/conftest.py:591`
- **Evidence:** none of the four call sites (`test/test_io.py:6140`, `6148`; `test/test_term.py:778`, `905`) passes it.
- **(a) Evidence type:** none of the five. **(b) Anti-pattern:** speculative knob. **(c) Simpler form:** drop the
  parameter.
- **Severity:** advisory (YAGNI)

**JD-010: Tests that assert removed names stay removed**
- **Protocol:** YAGNI Evidence Sweep
- **Category:** YAGNI candidate - named anti-pattern: tests for code paths that don't exist
- **Recommended resolution:** Either cite missing evidence and keep them (the repo has a precedent,
  `test_the_old_name_is_gone`), or replace with the simpler version: drop the `hasattr`/`__all__` absence checks and
  keep only the `TypeError` check for `is_unicode=`, which is behaviour a caller can see.
- **Location:** `test/test_term.py:408-412`, `471-475`, `722-724`
- **Evidence:** `assert not hasattr(yuio.term, "get_tty_ostream")`, `assert not hasattr(yuio.term, "_same_device")`,
  `assert not hasattr(yuio.term, "stream_is_unicode")`.
- **(a) Evidence type:** no incident, and no mechanism by which the names would come back. **(b) Anti-pattern:** tests
  for absent code. **(c) Simpler form:** delete them. pyright on the call sites and the Sybil doc run already fail on a
  stale reference.
- **Severity:** advisory (YAGNI)

### Protocol 8 - Plain-Language Reframing

**JD-003: `None` and `ColorSupport.NONE` mean opposite things on the same parameter**
- **Protocol:** Plain-Language Reframing
- **Location:** `yuio/term.py:573`, `yuio/term.py:656`, `yuio/io.py:3194-3196`; `.agents/skills/yuio/references/io-output.md:293-294`
- **Evidence:** `color_support: ColorSupport | bool | None = ColorSupport.NONE`. Here `None` "detects" and
  `ColorSupport.NONE` (the default) is "no colour".
- **What the artifact leaves unclear:** said out loud, "pass none to get colour; the default is none and gives no
  colour" sounds wrong. The change introduced `None` on these three signatures. Before, `None` was rejected there
  (removed test `test_none_is_not_a_color_level_here`).
- **Why this matters (in plain terms):** one typo (`ColorSupport.NONE` vs `None`) turns detection on or off, and
  neither pyright nor the runtime will catch it. The agent reference also shows only the default, not that `None` is
  accepted.
- **Related questions:** Q15 / OQ3 (open).
- **Standard or precedent:** plan D4 (keeps the default; does not address the spelling).
- **Specialist to consult:** N/A (API naming; `user-experience-designer` only if the team treats API ergonomics as UX)
- **Severity:** Worth clarifying
- **Suggested next step:** answer OQ3. The cheapest fix is a one-line warning in the `color_support` docstring and the
  agent reference. A distinct sentinel would remove the hazard.

**JD-007: The `None` docstring omits two cases the code applies before `TERM`**
- **Protocol:** Plain-Language Reframing
- **Location:** `yuio/term.py:597-601`; code at `yuio/term.py:631-634` and `_detect_color_support_from_env`
  (`yuio/term.py:881-884`)
- **Evidence:** docstring: `"otherwise the level TERM and COLORTERM describe is applied if the stream is the controlling
  terminal"`. In the code, a Windows console with VT processing gets `ANSI_TRUE` regardless of `TERM`, and in a CI run
  the vendor level replaces `TERM`. The `True` bullet mentions CI; the `None` bullet does not. `setup(color=)` repeats
  the same wording (`yuio/io.py:886-889`).
- **Why this matters (in plain terms):** a Windows or CI reader following the docstring would predict the wrong level.
- **Related questions:** Q2 (answered).
- **Standard or precedent:** plan D1.
- **Specialist to consult:** N/A
- **Severity:** Polish
- **Suggested next step:** add "(the CI vendor's level in CI; true colour on a Windows console)" to the `None` bullet.

## Junior-Developer Review Summary

### What I Don't Understand Yet

1. OQ1 - which real launchers give a non-controlling terminal, and whether plain is right for them (JD-001).
2. OQ2 - where "`COLUMNS` describes the controlling terminal" comes from (JD-002).
3. OQ3 - whether the `None`/`ColorSupport.NONE` collision is acceptable (JD-003).
4. OQ4 - whether `_has_console_window` is private on purpose (JD-004, JD-008).
5. OQ5 - whether public `same_device` should exclude `NUL` on Windows (JD-005).

### What the Artifact Seems to Assume

- A terminal that is not the controlling terminal was not meant for this program (JD-001). If wrong: pseudo-terminals
  that tools provide (pre-commit) lose colour.
- An exported `COLUMNS` reports the controlling terminal (JD-002). If wrong: pinning the width with `COLUMNS` in CI
  stops working for `get_tty_size`, with no warning.
- `isatty()` on Windows is good enough for `same_device`, though not for `_is_ctty` (JD-005). If wrong: `NUL` counts
  as the console.

### Where the Artifact Conflicts with How We Already Work

- JD-004: the plan's goal says every device fact `yuio.io` reads is public; `_has_console_window` is not.
- JD-006: public docstrings describe callers and decisions (CLAUDE.md comment etiquette 1, 3), and one is inaccurate
  for bare `CI`. The repo has no ADRs (CLAUDE.md: "ADRs: none tracked").

### Where a Specialist Should Take Over

None needed. The branch already defers Windows checks to CI.

### What "Done" Looks Like - and What It Doesn't

The plan's gates and tests define "done" well. The gap is JD-005: making `same_device` public turns its Windows
behaviour into a contract that the docstring does not describe.

### What the Artifact Includes That Has No Evidence of Being Needed

- JD-008: `_has_console_window` - replace with `is_foreground(None)` behind `os.name == "nt"`.
- JD-009: `run_on_a_terminal(extra_env=)` - drop until a test needs it.
- JD-010: tests that check removed names are gone - keep only the `is_unicode=` `TypeError` check, or keep all of them
  with the existing precedent as the cited reason.

### The Artifact in Plain Terms

"Detect colour only on the terminal you were launched from; force it anywhere; the default for your own streams is
plain." That sentence holds up. It wobbles in three places. "Launched from" is narrower than "a terminal someone gave
you on purpose" (JD-001). The `None` vs `NONE` spelling makes the sentence easy to invert in code (JD-003). And the
docstring for "detect" leaves out the CI and Windows cases (JD-007).
