# Feature Implementation Plan: IO Channels and Shared Destinations

Restructures `yuio.io` so that a channel owns where its messages go and formatting state follows the destination rather than the process. The posture is a single clean break inside the 3.0 bump that is already committed, preceded by one crash fix released on its own, and gated on a test harness taught to tell two destinations apart before any behavior lands.

## Source Specification

- **Feature specification:** [feature-specification.md](feature-specification.md)
- **Specification decision log:** [artifacts/decision-log.md](artifacts/decision-log.md)
- **Specification team findings:** [artifacts/team-findings.md](artifacts/team-findings.md)
- **Specification technical notes:** [artifacts/feature-technical-notes.md](artifacts/feature-technical-notes.md)
- **Test strategy (test-engineer, R1):** [artifacts/test-strategy.md](artifacts/test-strategy.md)
- **Discovery notes:** [artifacts/.discovery-notes.md](artifacts/.discovery-notes.md)
- **Out-of-scope defect list:** [../yuio-io-source-bugs.md](../yuio-io-source-bugs.md)
- **Specification decisions this plan inherits:** D1–D29. The divergences recorded under [D-14](artifacts/implementation-decision-log.md#d-14-spec-divergences-are-reconciled-into-the-spec) have been reconciled: D6, D17, T1 and F9 now describe what will be built, and D27, D28 and D29 were added to cover binding at setup, the secret-skip report, and where progress renders.
- **Specification open items this plan must respect or resolve:** none recorded in the specification. Two questions surfaced during implementation planning are carried in Open Items below.

Specification decisions are written `D1`–`D29`; implementation decisions in this plan are written `D-1`–`D-23`.

## Outcome

When this plan is executed, `yuio.io` exposes `yuio.io.stdout` and `yuio.io.stderr` as lazily built module attributes, and `yuio.io.stderr` *is* the default channel behind the module-level message functions ([D-5](artifacts/implementation-decision-log.md#d-5-the-standard-error-channel-is-the-default-channel)). A channel names its destination once, at construction, and reports it back. Message calls carry content, presentation flags, and an optional formatting context, and nothing else.

Inside the package, the output manager no longer exists as a process-wide singleton. Its fields live on a destination: a base type holding the terminal, the theme, and the heading-separation flag, and a default-destination subclass adding the render context, suspension, the task tree, the background refresh thread, the signal handler and the exit hook. Exactly one instance of that subclass exists, the destination the default channel points at; a channel a caller builds over a terminal gets the base type ([D-1](artifacts/implementation-decision-log.md#d-1-the-io-manager-becomes-the-default-channels-destination)). The built-in channels are grouped once at setup by pairwise open-file comparison and share one state object; a channel the caller constructs owns its own ([D-2](artifacts/implementation-decision-log.md#d-2-no-destination-registry), [D-3](artifacts/implementation-decision-log.md#d-3-built-ins-are-grouped-once-at-setup-by-pairwise-open-file-comparison)).

Observable results: a heading separates from prior output only when something was written to that same destination; suspending output for a prompt on the terminal does not stall a log file; a question appears where ordinary messages appear and is skipped, with a report, when nobody can answer it; and `str()` on a lazily formatted value stops crashing on a worker thread — that last one released ahead of everything else ([D-12](artifacts/implementation-decision-log.md#d-12-the-crash-fix-lands-on-main-first-and-is-backported-last)).

## Context

- **Driving constraint:** a major version bump is already committed — the changelog's unreleased section carries three breaking changes unrelated to this feature — so the break is free in versioning terms and the window is open now. Independently, a P1 crash reachable from `str()` on any lazily formatted value is live on a Production/Stable package and should not wait behind a migration.
- **Stakeholders:** the package author, who owns the public surface and the specification; developers building command-line programs with yuio, for whom success is that destination, appearance, and interactivity are predictable from a channel; unattended runners, for whom success is that a redirected input stream completes the run instead of hanging; and the maintainer of the bundled agent references and cookbook, all in-repo and updated in the same change.
- **Future-state concern:** the single process-wide lock now guards state that is per-destination. Writes still execute while it is held, so a blocked write to one destination stalls the others — pre-existing, unchanged, and documented rather than fixed ([D-22](artifacts/implementation-decision-log.md#trivial-decisions)). Watch for contention only if a caller reports it; there is no performance budget to measure against.
- **Out-of-scope boundary:** the nine defects in [../yuio-io-source-bugs.md](../yuio-io-source-bugs.md) are not fixed here, with two deliberate exceptions handled by sequencing ([D-12](artifacts/implementation-decision-log.md#d-12-the-crash-fix-lands-on-main-first-and-is-backported-last), [D-13](artifacts/implementation-decision-log.md#d-13-the-discarded-theme-fix-folds-into-the-break)). The specification's own Deferred list stands unchanged. No compatibility layer is built for the removed destination arguments.

## Team Composition and Participation

Two rounds, medium sizing. Full round-by-round detail lives in [artifacts/implementation-iteration-history.md](artifacts/implementation-iteration-history.md).

| Specialist | Status | Key Input |
|------------|--------|-----------|
| `project-manager` | Coordinator | Facilitated both rounds, ruled the spec-maturity gate not tripped in R1, and synthesized this plan. Owns [D-14](artifacts/implementation-decision-log.md#d-14-spec-divergences-are-reconciled-into-the-spec) and [D-17](artifacts/implementation-decision-log.md#d-17-identity-first-then-layout-state-then-suspension). |
| `junior-developer` | Active | Raised eight of the twenty R1 claims, including the two that reshaped the design: that nothing said what seeds the theme and the render context once the terminal stops being process-wide (C-1), and that per-use resolution is a behavior change rather than a preservation of current behavior (C-15). Four of its claims escalated to the author and drove the R2 redesign. |
| `test-engineer` | Active | Established that the harness fix is additive, not a rewrite (C-9); found that every mocked output stream reports the same file descriptor (C-10); found the export test one-directional (C-11); concluded no pseudo-terminal is needed. Full report at [artifacts/test-strategy.md](artifacts/test-strategy.md). |
| `concurrency-analyst` | Active | Ruled per-destination locks a YAGNI candidate that would invent a deadlock (C-4); triaged the canvas-width read as benign staleness with an in-repo precedent (C-19); re-engaged in R2 to confirm the base/subclass split adds no race (C-21). |
| `risk-analyst` | Active | Split the defect sequencing on fix-site evidence (C-12); confirmed the major bump is already committed (C-13); flagged that the ninety-day churn is concentrated in this exact subsystem with no released consumer exercising it (C-14). |

## Implementation Approach

### Architecture and Integration Points

The change is contained in one package. `yuio/io.py` is the primary target; `yuio/string.py`, `yuio/widget.py`, `yuio/term.py`, and `yuio/app.py` are touched at their existing seams, as recorded in [artifacts/.discovery-notes.md](artifacts/.discovery-notes.md).

**The manager becomes a destination.** Today `_IoManager` (`yuio/io.py:4523`) is a lazily constructed process-wide singleton holding three terminals, one theme, one render context, one suspension counter, one task tree, one heading flag, and one background thread. It folds into a two-level destination type ([D-1](artifacts/implementation-decision-log.md#d-1-the-io-manager-becomes-the-default-channels-destination)), and is renamed to say what it now is ([D-10](artifacts/implementation-decision-log.md#d-10-the-manager-type-is-renamed-for-what-it-now-is-the-default-destination)). The base type is what a file destination needs; the subclass is what a terminal destination additionally needs. Nothing else in the package holds a manager reference that survives the rename unchanged.

**No registry.** Earlier shapes proposed a keyed registry with buckets, weak keys, and file-identity tuples. That is deleted ([D-2](artifacts/implementation-decision-log.md#d-2-no-destination-registry)). Setup constructs the shared state and wires it into the built-in channels; a caller-constructed channel gets its own state and shares with nothing. This removes the lookup-or-create step that R1 had identified as the single point every other guarantee rested on, and with it the race that step created.

**Grouping happens once.** At setup the built-in streams are compared pairwise with `os.path.sameopenfile`, and matching streams share one state object ([D-3](artifacts/implementation-decision-log.md#d-3-built-ins-are-grouped-once-at-setup-by-pairwise-open-file-comparison)). Because the set is fixed and small, no hashable key and no classification ladder is needed. No file-identity comparison exists in the tree today, so this is new code rather than a modification.

**Binding is at setup.** Channels bind to the streams captured at setup; the streams are wrapped afterwards ([D-4](artifacts/implementation-decision-log.md#d-4-channels-bind-to-the-streams-captured-at-setup)). `orig_stdout()` and `orig_stderr()` (`yuio/io.py:826-841`) already return captured originals, and the test harness already sets those captures before constructing the manager and clears them after (`test/conftest.py:240-244`), so this matches what the code and the suite already do. It also contradicts the specification in two places; see [D-14](artifacts/implementation-decision-log.md#d-14-spec-divergences-are-reconciled-into-the-spec).

**Dependency inversion at the formatting boundary.** `yuio/string.py` currently reaches up into `yuio.io` from `_StrBase.__str__` through a function-scoped import. Specification decision D26 replaces that with a slot the formatting layer owns and the output layer fills on import. This is the same call path as the crash fixed first, and the two are independent: the crash fix makes the current path safe, D26 removes the path.

### Data Model and Persistence

Nothing is persisted. The "data model" here is in-process state and its ownership, which is what actually changes.

| State | Owned today | Owned after |
|---|---|---|
| Output terminal, paired input stream, capabilities | manager, three copies (`_term`, `_out_term`, `_err_term`) | one per destination, on the base type |
| Theme | manager, one process-wide instance | unchanged — one process-wide instance, now derived from the default destination's terminal ([D-9](artifacts/implementation-decision-log.md#d-9-the-theme-stays-process-wide)) |
| Heading-separation flag (`_printed_some_lines`) | manager, one flag for all streams | base destination |
| Render context | manager | terminal destination subclass |
| Suspension counter and pending output (`_suspended`, `_suspended_lines`) | manager, process-wide | terminal destination subclass |
| Task tree and printed-task flag | manager | terminal destination subclass |
| Background refresh thread, `SIGCONT` handler, `atexit` hook | manager | terminal destination subclass |
| Grouping of the built-in channels | implicit — one manager, so everything shares | one shared state object wired in at setup ([D-3](artifacts/implementation-decision-log.md#d-3-built-ins-are-grouped-once-at-setup-by-pairwise-open-file-comparison)) |

There is no migration to run and no persisted format to expand and contract. The only "migration" is the caller's, and it is documented by the specification's surface-change table, carried into the changelog.

### Runtime Behavior

**Message path.** A message call resolves nothing about its destination: the channel already holds it. The channel supplies capabilities and formatting from its destination's terminal and theme, reads and updates the heading-separation flag on that destination, and emits. A channel that diverts emission — the log-task pane is the in-repo case — still resolves its destination for capabilities and formatting.

**Setup path.** Setup captures the process streams, compares them pairwise, constructs one state object per group, wires the built-in channels to their group's state, wraps the streams if asked, and establishes the process-wide theme default. Grouping and binding both happen exactly here and never again.

**Progress and suspension.** Animated progress renders on the default channel's destination; if that stream is redirected, progress stops ([D-6](artifacts/implementation-decision-log.md#d-6-progress-rendering-follows-the-default-channel)). The reason is worth recording rather than inferring: when the process's streams are redirected it cannot assume it owns the terminal, and drawing progress onto a terminal another process may be using is worse than losing the display. Secret prompts stay the deliberate exception and still target the terminal. A `SuspendOutput()` with no destination scopes to the default channel's destination, which is coherent precisely because of the progress rule ([D-7](artifacts/implementation-decision-log.md#d-7-a-destination-less-suspender-scopes-to-the-default-channel)).

**Concurrency.** One re-entrant lock, as today ([D-11](artifacts/implementation-decision-log.md#d-11-one-process-wide-lock-is-retained)). Per-destination locks are not introduced: no call path holds two, and adding them would invent a lock-ordering deadlock. Two properties are inherited unchanged and documented rather than fixed — writes execute while the lock is held, so a blocked write to one destination stalls others ([D-22](artifacts/implementation-decision-log.md#trivial-decisions)); and the canvas-width read remains unsynchronized, which is benign staleness with an in-repo precedent triaged the same way (Deferred).

**Question path.** A question uses the default channel's destination unless a terminal is named on the call. A non-terminal input stream means the question is not asked: the unattended default applies or the call fails, the stream is left unread, and one line reports the skip at default verbosity. Secret-marked questions target the terminal by default and, when skipped, report that a default was applied without printing it ([D-18](artifacts/implementation-decision-log.md#d-18-a-skipped-secret-question-does-not-print-its-default)).

**String conversion.** With the registered factory in place, converting a formatted value to a string builds a fresh context from the factory when the output layer has been imported, and otherwise a self-contained context with no capabilities. It constructs no manager, starts no thread, and installs no signal handler.

### External Interfaces

The public surface is the interface. Its full before-and-after is the specification's surface-change table; this plan does not restate it. Three implementation-side commitments attach to it:

- **Module attributes stay type-checkable.** `yuio.io.stdout` and `yuio.io.stderr` are built on first access via a module attribute hook defined in the runtime branch, with the names declared in a type-checking-only block so unknown-attribute detection is not disabled for downstream code ([D-8](artifacts/implementation-decision-log.md#d-8-lazy-module-attributes-stand)). The shape was verified against the project's strict checker only; it must be confirmed against all three checkers the project runs.
- **Removals are checked by hand.** The export-consistency test catches added public names and never removed ones, so a grep sweep over `yuio/`, `test/`, `docs/source/`, and `examples/` runs in the same change ([D-20](artifacts/implementation-decision-log.md#trivial-decisions)).
- **Child processes.** The editor and shell paths currently pin two of three streams to the terminal (`yuio/io.py:2019-2024`). All three get pinned, and an unusable terminal stream produces a named error rather than a low-level stream failure. A child's error output therefore reaches the terminal even when the parent's output was redirected — a visibility change that belongs in the changelog.

The changelog is the publication target for the migration table; no new documentation destination is invented.

## Decomposition and Sequencing

Order follows the specification's own dependency fields and the risk analyst's sequencing ([D-17](artifacts/implementation-decision-log.md#d-17-identity-first-then-layout-state-then-suspension)). Units 1–4 precede the break; unit 2 ships and releases on its own.

| # | Work Unit | Delivers | Depends On | Verification |
|---|-----------|----------|------------|--------------|
| 1 | Citation and branch preflight | Every `file:line` anchor in the specification artifacts re-checked against `HEAD`; drift recorded ([D-23](artifacts/implementation-decision-log.md#trivial-decisions)) | — | Anchors resolve to the cited construct; `poe test` green on an untouched tree |
| 2 | Worker-thread signal fix, on the main branch; the patch release for the shipped line is unit 16, scheduled last | Signal installation and background-thread start no longer happen when the output layer is first touched off the main thread, by any route. Scoped to manager construction, not to string conversion; the later removal of the string-conversion route does not close the hazard ([D-12](artifacts/implementation-decision-log.md#d-12-the-crash-fix-lands-on-main-first-and-is-backported-last)) | 1 | Two regression tests built from the defect list's runnable reproductions — thread-pool `str()`, and a thread-count plus handler snapshot; `poe test-all`; released as its own changelog entry |
| 3 | Harness prerequisites | `_MockedOStream.fileno()` stops reporting a shared descriptor ([D-15](artifacts/implementation-decision-log.md#d-15-mocked-output-streams-stop-sharing-a-file-descriptor)); a class-local fixture giving a default channel whose destination differs from the terminal; a real-file fixture producing two handles on one file ([D-16](artifacts/implementation-decision-log.md#d-16-harness-changes-are-additive)) | 1 | A smoke test asserting the terminal, the default channel's destination, and the standard-stream channels are three independently observable legs; existing suite unchanged and green |
| 4 | Specification realignment | The specification and its companion artifacts were brought into line with this plan on the author's instruction: per-use resolution replaced by binding at setup, the classification rule replaced by built-ins-share, D17 narrowed, F9's resolution corrected, and three decisions added covering binding, the secret-skip report, and progress ([D-14](artifacts/implementation-decision-log.md#d-14-spec-divergences-are-reconciled-into-the-spec)) | — | Every anchor resolves; no stale grouping or per-use language remains outside rejected-alternatives records |
| 5 | Destination identity | Base destination and default-destination subclass, selected by being the default channel's destination rather than by terminal-ness; manager folded in and renamed; setup-time pairwise grouping; built-ins share one state object; caller-constructed channels independent; binding at setup ([D-1](artifacts/implementation-decision-log.md#d-1-the-io-manager-becomes-the-default-channels-destination), [D-2](artifacts/implementation-decision-log.md#d-2-no-destination-registry), [D-3](artifacts/implementation-decision-log.md#d-3-built-ins-are-grouped-once-at-setup-by-pairwise-open-file-comparison), [D-4](artifacts/implementation-decision-log.md#d-4-channels-bind-to-the-streams-captured-at-setup)) | 3, 4 | Grouping asserted across the three redirection shapes, including the real-file `2>&1` case; descriptor-less streams distinct; two different terminals distinct; **a channel keeps the stream it was bound to** — reassign the live process stream after setup, write again, assert the write still lands on the originally captured buffer; **two caller-constructed channels on one open file do not share layout state**; Linux, macOS, and Windows CI legs |
| 6 | Theme | One process-wide theme derived from the default destination's terminal; destinations hold none; forced colour on a non-terminal uses that theme; the per-channel override is repaired ([D-9](artifacts/implementation-decision-log.md#d-9-the-theme-stays-process-wide)) | 5 | Forced-colour non-terminal renders with the process-wide theme; with nothing probed, the defined default is used; a per-channel theme override takes effect, which it does not today |
| 7 | Layout state per destination | Heading-separation flag moves onto the base destination | 5 | Writing to one destination does not add a separator on another; two handles on one file do share separation state |
| 8 | Suspension, progress, and tasks scoped to the destination | Suspension counter, pending output, task tree, render context, signal handler and exit hook on the default destination, of which exactly one exists; destination-less suspender scoped to the default channel; progress follows the default channel ([D-6](artifacts/implementation-decision-log.md#d-6-progress-rendering-follows-the-default-channel), [D-7](artifacts/implementation-decision-log.md#d-7-a-destination-less-suspender-scopes-to-the-default-channel)) | 5, 7 | Suspending a file channel does not pause terminal output and the reverse; progress stops when the default channel's stream is redirected; a secret prompt still reaches the terminal |
| 9 | Channel public surface | Destination named only on the constructor; the five scalar formatting overrides removed from message calls; lazy `stdout`/`stderr`; module-level context factory removed; channel destination accessor; discarded-theme fix folded in ([D-13](artifacts/implementation-decision-log.md#d-13-the-discarded-theme-fix-folds-into-the-break)) | 5, 6 | Export test plus grep sweep for removals; all three type checkers, including a deliberate misspelled-attribute check; a regression test for `theme=` written against the channel-level context factory; the public module-level factory is removed but a private helper of the same body survives until unit 13 deletes it, so the formatting layer's string conversion keeps working in between; the module-level factory has six real call sites, five in the output layer and one in the formatting layer, and none in the test suite. A same-named method on the render context is a different API in a different layer with seven uses and must not be touched by the sweep; the channel constructor is retyped with real named parameters so a removed argument raises rather than being silently absorbed ([D-24](artifacts/implementation-decision-log.md#d-24-the-channel-constructor-is-typed-rather-than-absorbing-keywords)) |
| 10 | Colour policy | Pre-parse scan boundaries; setup no longer takes colour; forced colour reaches every destination | 6 | Scan stops at the end-of-options separator, accepts a joined value and the bare flags but not a separated value, treats an unrecognised value as absent; `setup()` rejects a colour argument |
| 11 | Questions and prompts | Prompts follow their channel; `term=` and `allow_redirected_input=`; skip report including the secret rule; prompt-style ladder; plain prompt lists choices; resume notice on the terminal; secret prompts default to the terminal ([D-18](artifacts/implementation-decision-log.md#d-18-a-skipped-secret-question-does-not-print-its-default)) | 8, 9 | Prompt routing asserted on the separated fixture; skip report lands on the destination the question would have used; a skipped secret question prints no value |
| 12 | Child-process stream pinning | All three streams point at the terminal; unusable streams produce a named error | 8 | Editor and shell tests assert the launch arguments rather than buffer content ([D-21](artifacts/implementation-decision-log.md#trivial-decisions)) |
| 13 | String-conversion factory slot | Formatting layer owns the slot; output layer registers on import; a fresh context per conversion; upward import removed | 9 | A subprocess-isolated test: a process importing only the formatting layer renders without capabilities, starts no thread, and installs no handler |
| 14 | Consumers, documentation, changelog | `yuio/cli.py`, `yuio/scripts/showkey.py`, `examples/cookbook/print_to_file.py`, `docs/source/cookbook/print_to_file.rst`, and the nine bundled agent-reference files updated; changelog entry carrying the migration table, the progress behavior change, the child-stderr change, and the four divergences | 9, 11, 12, 13 | `poe doc` builds; sybil doc tests pass; the grep sweep returns no stale references |
| 15 | Comment cleanup and full gate | Comment-etiquette pass: implementation detail in comments not docstrings, comments describing current state only, no specification, note, or finding identifiers anywhere in code ([D-19](artifacts/implementation-decision-log.md#trivial-decisions)) | 14 | `poe lint`; `tox -e type-pyright`, `type-ty`, `type-pyrefly`; `poe test-all`; `poe test-extra`; `poe ci` |
| 16 | Backport and patch release | The crash fix from unit 2 cherry-picked onto a branch cut from the last released tag and released as a patch, carrying nothing else ([D-12](artifacts/implementation-decision-log.md#d-12-the-crash-fix-lands-on-main-first-and-is-backported-last)) | 2, 15 | Both reproductions fail at the tag and pass after the cherry-pick; `poe test-all` on the backport branch, which does not inherit the break's test changes; changelog entry naming only the crash fix |

## RAID Log

### Risks

| ID | Risk | Likelihood | Severity | Blast Radius | Reversibility | Owner | Mitigation |
|----|------|------------|----------|--------------|---------------|-------|------------|
| R1 | `yuio/io.py` is the most-churned file in the package and three unreleased changes landed in this exact subsystem, so in-flight work conflicts with the break | High | Medium | This change's own diff | High — everything conflicting is unreleased | Implementer | Preflight re-verification (unit 1); land units in order so each rebase is small; keep unit 2 independent of the break |
| R2 | The harness collapses the terminal, the default channel, and the standard streams onto one buffer, so a regression that swaps one destination for another passes silently | High if tests lag code | High | Every behavior the feature commits to | High | `test-engineer` | Unit 3 lands before unit 5; no behavior unit is accepted without an assertion on a separated leg |
| R3 | Pairwise open-file comparison may fail to merge two handles that share one console on Windows, where identity data is unreliable for console handles — the exact hazard the specification's terminal-first ordering existed to avoid | Medium | Low | Windows only; a missing blank line, because two channels on one console would keep separate layout state | High — a terminal short-circuit before the comparison is a small guard | Author | Verified manually on Windows rather than by continuous integration, since no runner fixture can produce a console handle; if it fires, reopen [D-3](artifacts/implementation-decision-log.md#d-3-built-ins-are-grouped-once-at-setup-by-pairwise-open-file-comparison) and add the short-circuit |
| R4 | The lazy-attribute shape was verified against one type checker; the project runs three | Medium | Medium | The public module surface | Medium — the fallback is accessor functions, which is a specification-level change | Implementer | Confirm under all three checkers in unit 9, before the surface spreads through documentation and examples |
| R5 | The four bundled agent-reference files are mid-edit in the working tree, so the documentation unit conflicts with uncommitted work | Medium | Low | Documentation only | High | Author | Unit 14 runs last; confirm the working tree state with the author before editing those files |
| R6 | Users who redirect one standard stream lose animated progress, with no opt-out | Medium | Low | User-visible behavior change | Medium | Author | Name the change and its reasoning explicitly in the changelog; the knob stays unbuilt until someone asks (Deferred) |

### Assumptions

| ID | Assumption | What Changes If Wrong | Verifier | Status |
|----|------------|-----------------------|----------|--------|
| A1 | The author accepts the rename and per-destination theme storage | Both are reversible; declining the theme split forces the channel-level theme override to be documented as process-wide only and narrows the discarded-theme fix | Author | Open |
| A2 | Binding at setup preserves every capture pattern the package supports | Per-use resolution returns, bringing back the grouping cache and its invalidation | `yuio/io.py:826-841`; `test/conftest.py:240-244` | Verified |
| A3 | No released consumer exercises the three unreleased changes already in this subsystem | The break stops being free and needs a compatibility story | Changelog unreleased section | Verified |
| A4 | Pairwise open-file comparison answers the three redirection shapes on macOS and Windows as it does on Linux | R3 fires; [D-3](artifacts/implementation-decision-log.md#d-3-built-ins-are-grouped-once-at-setup-by-pairwise-open-file-comparison) gains a terminal short-circuit | CI matrix in `.github/workflows/ci.yaml`, which already runs ubuntu, macos, and windows | Open |
| A5 | The lazy-attribute shape satisfies pyright, ty, and pyrefly | R4 fires; module attributes fall back to accessor functions, which reverses a specification decision | `tox -e type-pyright`, `type-ty`, `type-pyrefly` | Open |
| A6 | 3.0 is already committed, so this feature joins a break rather than causing one | The break needs its own justification and possibly a deprecation cycle | Changelog unreleased section, three breaking entries | Verified |
| A7 | No caller needs animated progress on a redirected stream | The opt-out knob deferred under YAGNI is reopened | Field reports after release | Runtime-only |

### Issues

| ID | Issue | Owner | Next Step |
|----|-------|-------|-----------|
| I1 | Line numbers throughout the specification artifacts predate commit `6642443` and have drifted; three checked during synthesis had all moved | Implementer | Unit 1 re-verifies every anchor before it is used |
| I2 | The test strategy's grouping finding asserts that two unrelated terminal-flagged terminals are one destination — a contract the adopted design deletes, since grouping is by pairwise open-file comparison over the built-ins only | `test-engineer` | Rewrite that finding as pairwise-comparison cases before it is used to author tests in units 3 and 5 |
| I3 | The specification does not say what a skip report prints for a secret-marked question; the safe reading is committed in [D-18](artifacts/implementation-decision-log.md#d-18-a-skipped-secret-question-does-not-print-its-default) but has not been put to the author | Author | Confirm or overrule before unit 11 lands |

### Dependencies

| ID | Dependency | Owner | Status |
|----|------------|-------|--------|
| Dep1 | Author confirmation on the rename and the theme split | Author | Open, non-blocking — both are implemented as recommended unless declined |
| Dep2 | The 3.0 major bump this break rides on | Author | Committed — three breaking entries already unreleased |
| Dep3 | macOS and Windows CI legs, to verify grouping off Linux | Repository CI | Available in `.github/workflows/ci.yaml` |

## Testing Strategy

Sourced from `test-engineer`'s full report at [artifacts/test-strategy.md](artifacts/test-strategy.md), corrected in one place by I2 above.

- **Observable behaviors to test:** heading separation scoped to a destination; two built-in channels on one open file sharing separation state; two built-in channels on different files not sharing it; a descriptor-less stream always distinct; suspension on one destination not stalling another; progress stopping when the default channel's stream is redirected; a secret prompt still reaching the terminal when it does; prompt routing to the default channel's destination; a skipped question's report — its destination, its content, and its silence about secret values; the plain prompt listing its choices; the resume notice targeting the terminal; the child process receiving all three streams; forced colour reaching a non-terminal with the probed theme; `theme=` on a channel actually taking effect; and a process that imports only the formatting layer rendering without capabilities and starting nothing.
- **Test doubles posture:** in-memory buffers for everything except open-file identity. Stubs for queries — terminal capability flags are dataclass fields already, and continuous-integration detection and foreground detection are module-level seams the suite already monkeypatches. Mock expectations for commands — the child-process launch is asserted on its arguments, not its output ([D-21](artifacts/implementation-decision-log.md#trivial-decisions)). One real file, opened under `tmp_path` with a second handle via `os.dup`, is the only integration-level fixture, and it exists solely for the `2>&1` shape.
- **Edge cases requiring coverage:** end-of-input at the first read and during a retry; a terminal writable but not readable and the reverse; detected continuous integration with a physically reachable terminal, including for secret prompts; a closed destination; a reader closing a pipe; forced colour with nothing probed; the colour scan meeting an end-of-options separator, a separated value, and an unrecognised value.
- **Test levels:** unit for everything driven by buffers and dataclass flags, which is the large majority; integration for open-file identity and for the editor and shell launches, which already run real subprocesses; one subprocess-isolated test for the import-order contract of the registered factory, because any earlier import of the output layer in the same session invalidates its premise.
- **Prerequisites, not optional:** the mocked-stream descriptor fix ([D-15](artifacts/implementation-decision-log.md#d-15-mocked-output-streams-stop-sharing-a-file-descriptor)) and the two additive fixtures ([D-16](artifacts/implementation-decision-log.md#d-16-harness-changes-are-additive)) land before the first behavior that has to be observed. No pseudo-terminal is introduced.
- **Regression tests that must land with their fixes:** the two worker-thread symptoms, in unit 2; the discarded theme argument, in unit 9, written against the channel-level context factory so it survives the removal of the module-level one ([D-13](artifacts/implementation-decision-log.md#d-13-the-discarded-theme-fix-folds-into-the-break)).
- **A known blind spot:** the export-consistency test never notices a removed public name, so removals are covered by the grep sweep in units 9 and 14 rather than by CI ([D-20](artifacts/implementation-decision-log.md#trivial-decisions)).

## Security Posture

No security specialist was engaged; the surface is small and confined to secret prompts, but it is real and the feature widens it.

- **A secret value never appears in a record, including a skip report.** The specification commits to the first half; the second is committed here, because a detected continuous-integration run skips secret prompts by construction, making the skipped-secret path the common one in exactly the environment most likely to capture output into a log ([D-18](artifacts/implementation-decision-log.md#d-18-a-skipped-secret-question-does-not-print-its-default)).
- **Secret prompts remain the exception to progress following the channel.** They still target the terminal, so a redirected default channel cannot route a password prompt into a log file ([D-6](artifacts/implementation-decision-log.md#d-6-progress-rendering-follows-the-default-channel)).
- **The warned fallback is a mitigation and must be tested as one.** When the terminal cannot be reached for both reading and writing, a secret prompt warns that the answer may be visible and then reads from the ordinary destination without suppressing echo. The warning is the entire control; a test asserts it is emitted before the read, not after.
- **Detected continuous integration suppresses secret prompts with no exemption**, even when a terminal is physically reachable.
- **Child-process stream pinning changes what is visible where.** Pinning all three streams to the terminal means a child's error output reaches the terminal even when the parent's output was redirected for capture. This is a visibility change rather than a leak of secrets, and it belongs in the changelog so an operator capturing output is not surprised by what stops appearing in the capture.
- No credentials are stored, no new network or filesystem surface is added, and no untrusted input is parsed by this change.

## Definition of Done

- [ ] The worker-thread crash fix is scoped to manager construction and lands on the main branch early with regression tests for both routes; it is separately released to the shipped line from a branch cut from the last released tag, carrying nothing else ([D-12](artifacts/implementation-decision-log.md#d-12-the-crash-fix-lands-on-main-first-and-is-backported-last)).
- [ ] The harness can express three independent legs — the terminal, the default channel's destination, and the standard-stream channels — and the mocked descriptor no longer collides ([D-15](artifacts/implementation-decision-log.md#d-15-mocked-output-streams-stop-sharing-a-file-descriptor), [D-16](artifacts/implementation-decision-log.md#d-16-harness-changes-are-additive)).
- [ ] Setup groups the built-in channels once by pairwise open-file comparison, verified across all three redirection shapes on Linux and macOS. The console case is verified **manually by the author on Windows**, not by continuous integration: no committed fixture can produce a console handle on a runner, and a test reading the job's own streams would be testing pipes while appearing to test consoles. The manual check is that the standard output and error channels share one state object when both are attached to a console, observed as heading separation carrying across them ([D-3](artifacts/implementation-decision-log.md#d-3-built-ins-are-grouped-once-at-setup-by-pairwise-open-file-comparison)).
- [ ] A heading separates only on evidence of prior output to that same destination, and suspending one destination does not stall another.
- [ ] Two channels the caller constructed against one open file keep independent layout state, and a channel keeps the stream it was bound to when the process stream is reassigned afterwards ([D-2](artifacts/implementation-decision-log.md#d-2-no-destination-registry), [D-4](artifacts/implementation-decision-log.md#d-4-channels-bind-to-the-streams-captured-at-setup)).
- [ ] Progress stops when the default channel's stream is redirected, and a secret prompt still reaches the terminal in the same run ([D-6](artifacts/implementation-decision-log.md#d-6-progress-rendering-follows-the-default-channel)).
- [ ] `yuio.io.stdout` and `yuio.io.stderr` resolve lazily, and a misspelled module attribute is reported as an error by pyright, ty, and pyrefly ([D-8](artifacts/implementation-decision-log.md#d-8-lazy-module-attributes-stand)).
- [ ] `theme=` on a channel takes effect, with a regression test written against the channel-level context factory ([D-13](artifacts/implementation-decision-log.md#d-13-the-discarded-theme-fix-folds-into-the-break)).
- [ ] A skipped question reports itself on the destination it would have used, naming the question, the reason, and the value used; a skipped secret question reports the same way but states only that a default was applied ([D-18](artifacts/implementation-decision-log.md#d-18-a-skipped-secret-question-does-not-print-its-default)).
- [ ] A process importing only the formatting layer converts a value to a string without constructing a manager, starting a thread, or installing a handler.
- [ ] Passing a removed constructor argument or message keyword raises rather than being silently accepted ([D-24](artifacts/implementation-decision-log.md#d-24-the-channel-constructor-is-typed-rather-than-absorbing-keywords)), and global setup no longer accepts a terminal.
- [ ] Every in-repo consumer, the cookbook example and its documentation page, and the nine bundled agent references use only the surviving surface; the grep sweep for removed names is clean ([D-20](artifacts/implementation-decision-log.md#trivial-decisions)).
- [ ] The changelog entry carries the migration table, the progress behavior change, the child-stderr change, and the four specification divergences ([D-14](artifacts/implementation-decision-log.md#d-14-spec-divergences-are-reconciled-into-the-spec)).
- [ ] The comment-etiquette pass is done: no specification, technical-note, or review-finding identifiers appear in code comments; implementation detail sits in comments rather than docstrings; comments describe the current state only ([D-19](artifacts/implementation-decision-log.md#trivial-decisions)).
- [ ] `poe ci` is green, and `poe test-all` passes on every supported Python version.

## Specialist Handoffs for Implementation

- **`test-engineer`** — dispatch before unit 3 is written, to rewrite the grouping findings against pairwise comparison (I2); needs [artifacts/test-strategy.md](artifacts/test-strategy.md) and [D-3](artifacts/implementation-decision-log.md#d-3-built-ins-are-grouped-once-at-setup-by-pairwise-open-file-comparison). Dispatch again before unit 11 for the prompt-routing and skip-report cases; needs the fixtures from unit 3.
- **`concurrency-analyst`** — dispatch if a call path appears that needs two destinations updated atomically, or if per-destination locks are proposed again; needs the call-site requirement recorded as C-21 in [artifacts/implementation-iteration-history.md](artifacts/implementation-iteration-history.md).
- **`risk-analyst`** — dispatch when the crash fix is ready to release, and again before the break is tagged; needs the draft changelog entry and the divergence list.
- **`junior-developer`** — dispatch when the migration table is drafted into the changelog; needs the changelog entry and the surface-change table, and should be asked specifically whether a reader could migrate from it without the specification.

## Deferred (YAGNI)

### Per-destination locks

- **Why deferred:** fails the evidence test. No contention has been measured and no performance budget exists to measure it against. It would also invent a lock-ordering deadlock that does not exist today, since no call path holds two destination locks ([D-11](artifacts/implementation-decision-log.md#d-11-one-process-wide-lock-is-retained)).
- **Reopen when:** contention on the single lock is measured, or a call path needs two destinations updated atomically.
- **Source:** R1, `concurrency-analyst`.

### Destination registry with buckets, weak keys, and file-identity tuples

- **Why deferred:** replaced by the simpler version. Pairwise grouping of a fixed set at setup satisfies the same evidence with no key, no cache, and no invalidation ([D-2](artifacts/implementation-decision-log.md#d-2-no-destination-registry)).
- **Reopen when:** channels must be grouped after setup, or two independently constructed channels must share state.
- **Source:** R2, author.

### Weak-reference eviction machinery

- **Why deferred:** unnecessary under the adopted model. With no registry there is nothing holding destinations alive to evict.
- **Reopen when:** the registry returns.
- **Source:** R2, author.

### Pseudo-terminal test infrastructure

- **Why deferred:** fails the evidence test. Every committed behavior reduces to which stream a write lands on, a dataclass flag, an already-monkeypatched module seam, or subprocess argument wiring. The repository has no pseudo-terminal usage anywhere ([D-16](artifacts/implementation-decision-log.md#d-16-harness-changes-are-additive)).
- **Reopen when:** a behavior is committed that is observable only on a real terminal.
- **Source:** R1, `test-engineer`.

### A shared terminal-plus-theme carrier type

- **Why deferred:** single-implementation abstraction. Carried forward from the architecture pass that preceded this plan; the base destination already carries both without a separate type.
- **Reopen when:** a third context type appears, or a function must accept either context as one parameter.
- **Source:** architecture pass, carried into R1.

### Locking the canvas-width read

- **Why deferred:** benign staleness, with an in-repo precedent triaged the same way. The failure mode is a stale width, not corruption.
- **Reopen when:** free-threaded Python enters the support matrix.
- **Source:** R1, `concurrency-analyst`.

### A progress opt-out configuration knob

- **Why deferred:** not adopted. No caller has asked for one, and the behavior it would restore is the one [D-6](artifacts/implementation-decision-log.md#d-6-progress-rendering-follows-the-default-channel) deliberately removes.
- **Reopen when:** a user reports losing progress display in a workflow where the process demonstrably still owns the terminal.
- **Source:** R2, considered and declined.

### A dedicated tracking process for the remaining minor defects

- **Why deferred:** not adopted. The existing defect list is grounded, prioritised, and independently actionable; a second process would track the same nine items twice.
- **Reopen when:** the list outgrows a single file or a defect needs an owner and a date.
- **Source:** R1, `risk-analyst`.

## Open Items

- **OI-1:** Whether pairwise open-file comparison groups correctly on Windows, where the specification's own portability note warned against comparing console handles by identity, has been executed on Linux only (R3, A4). The author chose manual verification on Windows over the terminal-first guard that would remove the question, no runner fixture being able to produce a console handle.
  - **Resolves when:** the author runs the console check manually on Windows.
  - **Blocks implementation:** No — a terminal short-circuit before the comparison is a small, contained remedy if it fires.

## Summary

- **Outcome delivered:** destination and formatting state move from a process-wide manager onto per-destination objects wired into the built-in channels at setup, so where output lands and how it looks are predictable from the channel, with one crash fix released ahead of the break.
- **Team size:** 5 specialists — see [artifacts/implementation-iteration-history.md](artifacts/implementation-iteration-history.md)
- **Rounds of facilitation:** 2 — see [artifacts/implementation-iteration-history.md](artifacts/implementation-iteration-history.md)
- **Decisions committed:** 23 — see [artifacts/implementation-decision-log.md](artifacts/implementation-decision-log.md)
- **Decisions settled by evidence:** 12 — see [artifacts/implementation-decision-log.md](artifacts/implementation-decision-log.md)
- **Decisions settled by junior-developer reframing:** 0 — its eight R1 claims shaped four escalations rather than settling decisions directly
- **Decisions settled by user input:** 7 — see [artifacts/implementation-decision-log.md](artifacts/implementation-decision-log.md)
- **Decisions settled by project-manager synthesis:** 4 — the two recommendations, the divergence record, and the secret skip-report rule
- **Rejected alternatives recorded:** 38 — see [artifacts/implementation-decision-log.md](artifacts/implementation-decision-log.md)
- **Open items remaining:** 1
- **Recommendation:** Ship as planned. Unit 2 releases immediately and independently; the break proceeds through units 3–15 in order, with the one remaining open item, a manual check on Windows, answerable at any point.
