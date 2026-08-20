# Implementation Decision Log: IO Channels and Shared Destinations

Every implementation decision committed while planning this feature. Behavioral and implementation statements live in [../feature-implementation-plan.md](../feature-implementation-plan.md); round-by-round history lives in [implementation-iteration-history.md](implementation-iteration-history.md).

Decisions here are implementation-stage decisions, numbered `D-N`. They are distinct from the specification's own decisions, numbered `D1`–`D26` without a hyphen, which live in [decision-log.md](decision-log.md) and are inherited rather than re-decided.

File citations were re-verified against `HEAD` (commit `6642443`) during synthesis and had drifted from the numbers recorded in the source artifacts ([D-23](#trivial-decisions)).

## Trivial decisions

- D-19: Comment-etiquette cleanup pass — a final pass over the change removes comments that restate the code, moves implementation detail out of docstrings and into comments, and strips every reference to a specification decision, technical note, or review finding identifier, per `CLAUDE.md`. — Referenced in plan: Decomposition and Sequencing, Definition of Done.
- D-20: Removed public names get a grep sweep — the export-consistency test only catches added public names, so every removal is checked by an explicit grep over `yuio/`, `test/`, `docs/source/`, and `examples/` in the same change. — Referenced in plan: External Interfaces, Testing Strategy, Definition of Done.
- D-21: Editor and shell tests assert on launch arguments — the editor path hands real file descriptors to a subprocess, so its tests assert which streams the child receives rather than inspecting buffer content. — Referenced in plan: Decomposition and Sequencing, Testing Strategy.
- D-22: Write-under-lock stalling is inherited, not fixed — writes still execute while the single lock is held, so a blocked write to one destination stalls the others; this is pre-existing, unchanged by the feature, and documented as such. — Referenced in plan: Context, Runtime Behavior.
- D-23: Citations are re-verified against `HEAD` — line numbers in the specification artifacts predate commit `6642443` and have drifted, so each is re-checked before it is used. — Referenced in plan: Decomposition and Sequencing.

## Full decisions

### D-1: The io manager becomes the default channel's destination

- **Question:** what internal shape carries the state that stops being process-wide?
- **Decision:** the output manager folds into a destination type. A base destination holds the terminal, the theme, and the heading-separation flag. A specialised subclass adds the render context, the suspension counter with its pending-output list, the task tree, the background refresh thread, the signal handler and the exit hook. Exactly one instance of that subclass exists: the destination the default channel points at. Every other destination is the base type, including one over a terminal that a caller constructed. The three terminals the manager holds today collapse to one terminal per destination.
- **Rationale:** the split is by relevance, not by convenience. A destination that merely receives text needs capabilities, a theme, and a heading flag, and nothing else. Folding the manager in rather than keeping it beside the destinations avoids two owners for one set of fields. Selecting the subclass by *being the default channel's destination* rather than by *being a terminal* is what keeps the choice safe: the interactive entry points build a context over a terminal on every call, so a terminal-ness test would start a background thread and install a signal handler per prompt, which is the exact symptom the crash fix shipping in this same plan exists to remove. It is also consistent with progress rendering only ever happening on the default channel's destination, so no other destination has anything to animate.
- **Evidence:** `yuio/io.py:4523-4600` — one constructor holds `_out_term`, `_err_term`, `_term`, `_theme`, `_rc`, `_suspended`, `_suspended_lines`, the task tree, `_printed_some_lines`, and the `yuio_io_task_refresh` thread; author design in R2, replacing the single flat destination class assumed in R1; claim C-1.
- **Rejected alternatives:**
  - One flat destination class holding all five migrated fields — rejected because it gives every file destination a render context, a suspension counter, and a task tree it can never use.
  - Keep the manager alongside per-destination state — rejected because it leaves two owners for one set of fields, and every field in question is one that stops being process-wide.
- **Specialist owner:** implementer; `concurrency-analyst` owns the call-site requirement below.
- **Accepted cost:** scheduling the patch release last leaves the crash live on the released line for the duration of the break work. That was chosen knowingly, in exchange for cherry-picking a fix that has lived on the main branch and been exercised by the full suite rather than maintaining a parallel branch across the whole effort. The patch step depends only on the fix existing, not on the break's outcome, so it can be pulled forward if the break slips.
- **Scope correction:** the defect was originally scoped to string conversion. It is wider: the manager is built lazily on first use, so any first touch of the output layer from a worker thread raises, verified with a plain message call. The fix belongs at manager construction, and the later removal of the upward import from the formatting layer closes one route rather than the hazard.
- **Revisit criterion:** a third destination kind appears that needs some but not all of the subclass's fields.
- **Dissent (if any):** none. `concurrency-analyst` recorded a call-site requirement rather than an objection (C-21): code that resolves a destination once and later calls a subclass-only method must not assume the destination it holds is still the bound one.
- **Driven by rounds:** R1, R2
- **Dependent decisions:** D-2, D-3, D-6, D-7, D-9, D-10, D-17
- **Referenced in plan:** Outcome, Architecture and Integration Points, Decomposition and Sequencing

### D-2: No destination registry

- **Question:** how do two channels pointing at one place come to share state?
- **Decision:** there is no registry, no classification at message time, no weak keys, and no file-identity tuples. One shared state object is constructed at setup and wired into the built-in channels. A channel a caller constructs gets its own state and shares with nothing.
- **Rationale:** a keyed cache whose behaviour depends on classification is a source of surprise, and the set of channels that must share is fixed and known at setup. Removing the registry also removes its invalidation, its eviction, and the per-message identity check that fed it.
- **Evidence:** author decision in R2; C-23, tested — two terminals built over one stream never compare equal, because a fresh closed input stream is substituted each time, so a terminal-keyed cache dedups nothing; C-22 — with no lookup, the load-bearing lookup-or-create race disappears.
- **Rejected alternatives:**
  - A registry with buckets, weak keys, and file-identity tuples — rejected under the simpler-version test; the pairwise grouping in [D-3](#d-3-built-ins-are-grouped-once-at-setup-by-pairwise-open-file-comparison) satisfies the same evidence.
  - Keying destinations on the terminal type — rejected on executed evidence: it fails even the easy case (C-23).
  - Classifying per message — rejected because it pays an identity check on every write and only exists to support per-use resolution, which [D-4](#d-4-channels-bind-to-the-streams-captured-at-setup) removes.
- **Specialist owner:** implementer
- **Revisit criterion:** a caller needs two independently constructed channels to share layout state.
- **Dissent (if any):** none.
- **Driven by rounds:** R2
- **Dependent decisions:** D-3, D-4, D-11
- **Referenced in plan:** Outcome, Architecture and Integration Points, Decomposition and Sequencing, Deferred (YAGNI)

### D-3: Built-ins are grouped once at setup by pairwise open-file comparison

- **Question:** how does setup decide which built-in channels share one state object?
- **Decision:** at setup the built-in channels' streams are compared pairwise with `os.path.sameopenfile`; those that match share one state object. A stream that has no file descriptor is its own destination. The comparison never runs again.
- **Rationale:** the set is fixed and small, so no hashable key is needed, and pairwise comparison answers every redirection shape without a classification ladder.
- **Evidence:** executed in R2 across three redirection shapes (C-25) — both standard streams on the terminal share; `>f 2>&1` share; `>f` alone do not share; streams with no file descriptor are distinct. No file-identity comparison exists in the tree today: `grep -rn "sameopenfile\|st_ino\|os.fstat" yuio/ test/` returns nothing, so this is new code rather than a change to existing comparison.
- **Rejected alternatives:**
  - The specification's three-stage classification, terminal test first and then file identity — rejected because it exists to serve the registry that [D-2](#d-2-no-destination-registry) deletes. Its portability rationale does not disappear with it and is carried as a risk instead.
  - A hashable identity key per destination — rejected because nothing needs to look a destination up; the set is fixed at setup.
  - Comparing on every write — rejected because it costs a syscall per message for a grouping that cannot change after [D-4](#d-4-channels-bind-to-the-streams-captured-at-setup).
- **Specialist owner:** implementer
- **Revisit criterion:** the Windows CI job shows two console handles that share one console failing to merge into one destination, which is the direction this risk actually runs. The opposite failure, two distinct handles wrongly merging, is not the concern. Also revisit if a fourth built-in stream is added.
- **Dissent (if any):** the specification's own portability note argues against comparing console handles by file identity on Windows, and the author was offered a one-boolean terminal-first guard that would restore that protection. The author chose to keep pairwise comparison alone and verify on the Windows CI job instead. This is only a real verification if a test asserts it: the failure mode is a missing blank line, not an error, so an unaugmented suite would pass on a broken platform. The gating test is recorded as a Definition of Done item, and the terminal-first guard is the contained remedy if it fails.
- **Driven by rounds:** R2
- **Dependent decisions:** D-4, D-15, D-17
- **Referenced in plan:** Outcome, Architecture and Integration Points, Data Model and Persistence, Decomposition and Sequencing, RAID Log, Definition of Done, Specialist Handoffs for Implementation

### D-4: Channels bind to the streams captured at setup

- **Question:** does a built-in channel follow a later rebinding of the process streams?
- **Decision:** no. Channels bind to the streams captured at setup, and those streams are wrapped afterwards. `contextlib.redirect_stdout` applied after setup does not move yuio's channels.
- **Rationale:** the streams are inspected once at setup and wrapped after, so a channel writes to the stream captured then. Binding at setup also removes the grouping cache, its invalidation, and the per-message identity check that per-use resolution would require.
- **Evidence:** `yuio/io.py:826-841` — `orig_stdout()` and `orig_stderr()` return the captured originals when set, falling back to the live attributes only when they are not; `test/conftest.py:240-244` — the harness sets `_ORIG_STDERR`/`_ORIG_STDOUT`, constructs the manager, then clears them, so capture-then-construct is already the ordering the suite depends on; C-15 — the claim that per-use resolution preserves existing behaviour is false, since resolution today is late but cached once at manager construction.
- **Rejected alternatives:**
  - Per-use resolution, as the specification commits to — rejected because its stated justification (preserving existing behaviour) is factually wrong (C-15), and because it forces the grouping cache back into the design. The divergence is carried under [D-14](#d-14-spec-divergences-are-reconciled-into-the-spec).
  - Re-resolving only the destination accessor while messages stay bound — rejected because the accessor would then report a destination the channel does not write to.
- **Specialist owner:** implementer
- **Revisit criterion:** a caller reports a supported output-capturing or embedding pattern broken by binding at setup.
- **Dissent (if any):** none.
- **Driven by rounds:** R1, R2
- **Dependent decisions:** D-6, D-14, D-17
- **Referenced in plan:** Architecture and Integration Points, Decomposition and Sequencing

### D-5: The standard-error channel is the default channel

- **Question:** is the default channel the same object as the standard-error channel, or a distinct one aimed at the same stream?
- **Decision:** one object. `yuio.io.stderr` *is* the default channel that the module-level message functions write through.
- **Rationale:** two objects on one stream would carry two heading-separation states, and grouping them would exist only to undo the split. One object also makes the destination-less suspender and the progress rule below name one thing rather than two.
- **Evidence:** author input resolving OQ-3; C-5 — both readings were defensible from the specification and they describe different libraries, so the ambiguity had to be settled rather than inferred.
- **Rejected alternatives:**
  - A distinct default channel plus a distinct standard-error channel — rejected because it produces two layout states for one screen, which is the defect the feature exists to remove, inverted.
  - Naming the default channel something other than `stderr` — rejected because the migration table already maps the removed `to_stderr=` spelling onto `yuio.io.stderr`.
- **Specialist owner:** implementer
- **Revisit criterion:** setup gains the ability to retarget the default channel, which the specification defers.
- **Dissent (if any):** none.
- **Driven by rounds:** R1, R2
- **Dependent decisions:** D-6, D-7
- **Referenced in plan:** Outcome

### D-6: Progress rendering follows the default channel

- **Question:** where does animated progress render once destinations differ, and what happens when that stream is redirected?
- **Decision:** progress renders on the default channel's destination, as today. Redirecting that stream stops progress rendering. Secret prompts stay the deliberate exception and still target the terminal.
- **Rationale:** when the process's streams are redirected it cannot assume it owns the terminal, and drawing progress onto a terminal another process may be using is worse than losing the progress display.
- **Evidence:** author reasoning in R2 (C-26), consistent with the current gating, which draws progress on the manager's own terminal; C-24 established that where the bytes go and which layout state applies are separate concerns, so following the channel is a choice rather than a consequence.
- **Rejected alternatives:**
  - Progress always renders on the terminal regardless of redirection — rejected on the author's reasoning above: it draws on a device the process no longer owns.
  - A configuration knob to opt out of the new behaviour — not adopted; no caller asked for one (Deferred).
- **Specialist owner:** implementer
- **Revisit criterion:** a user reports losing progress display in a workflow where the process demonstrably still owns the terminal.
- **Dissent (if any):** none.
- **Driven by rounds:** R2
- **Dependent decisions:** D-7
- **Referenced in plan:** Runtime Behavior, Decomposition and Sequencing, Security Posture, Definition of Done, Deferred (YAGNI)

### D-7: A destination-less suspender scopes to the default channel

- **Question:** what does `SuspendOutput()` suspend when it is given no destination?
- **Decision:** the default channel's destination.
- **Rationale:** coherent under [D-6](#d-6-progress-rendering-follows-the-default-channel) — a redirected default channel means nothing is rendering there to corrupt, so scoping the suspension there costs nothing and needs no exception for the subprocess path.
- **Evidence:** author input resolving OQ-4; C-27 — the apparent conflict with the subprocess path was an artefact of mixing two packages; the public no-argument form exists today (`yuio/io.py:2827`) and the editor path uses it (`yuio/io.py:2017-2018`).
- **Rejected alternatives:**
  - Suspend every destination — rejected because it reinstates the process-wide pause the feature exists to scope down.
  - Require a destination argument — rejected because it breaks the public no-argument form and the internal editor path, both of which exist today.
- **Specialist owner:** implementer
- **Revisit criterion:** a caller needs to suspend a destination other than the default without naming a channel.
- **Dissent (if any):** none.
- **Driven by rounds:** R1, R2
- **Dependent decisions:** —
- **Referenced in plan:** Runtime Behavior, Decomposition and Sequencing

### D-8: Lazy module attributes stand

- **Question:** keep the specification's lazy module attributes for the built-in channels, or construct them eagerly?
- **Decision:** keep them. The module attribute hook is defined in the runtime branch and the attribute names are declared in a type-checking-only block, so unknown-attribute detection survives for callers.
- **Rationale:** the contradiction raised against the mechanism was that it defers something that costs nothing while weakening typo detection for every caller of a library module. The declaration block answers the second half, and the first half is not a reason to construct channels at import in a library.
- **Evidence:** author withdrew the contradiction in R2 (OQ-2); C-2 — the objection as raised; the specification's technical note, which verified the shape against the project's strict checker.
- **Rejected alternatives:**
  - Eager construction at import with late destination resolution — withdrawn by the author, and independently incompatible with [D-4](#d-4-channels-bind-to-the-streams-captured-at-setup).
  - A bare attribute hook with no declaration block — rejected because it tells every checker that any attribute name on the module resolves, disabling typo detection in downstream code.
- **Specialist owner:** implementer
- **Revisit criterion:** any of the three checkers rejects the declared shape.
- **Dissent (if any):** the contradiction was raised by `junior-developer` in R1 and withdrawn by the author in R2.
- **Driven by rounds:** R1, R2
- **Dependent decisions:** —
- **Referenced in plan:** External Interfaces, Definition of Done

### D-9: The theme stays process-wide

- **Question:** what owns the theme once the terminal stops being process-wide?
- **Decision:** one theme for the process, derived from the default destination's terminal when the output machinery is first built. Destinations hold no theme of their own. A non-terminal destination under forced colour uses that theme, which is what the specification's borrow rule amounts to when there is only one theme to borrow. A channel may still override the theme as a formatting setting.
- **Rationale:** an earlier reading of this decision claimed a single process-wide theme could not express the forced-colour borrow alongside the per-channel override. On inspection the two do not conflict: the borrow *is* using the one theme, and a channel override is a formatting setting orthogonal to destinations. The case that looks like it needs per-destination themes does not either, because decoration lookup already takes the unicode flag from the terminal at call time rather than from the theme, so destinations with different unicode support already get different decorations from one theme object. Storing a theme per destination would therefore add a capability nothing asks for, on a rationale that does not survive checking.
- **Evidence:** `yuio/io.py:4550-4556` builds exactly one theme from one terminal today, which this preserves rather than changes; theme construction reads the probed colours off the terminal it is given (`yuio/theme.py:1715-1719`); decoration lookup passes the terminal's unicode flag at call time (`yuio/string.py:2339-2345`); specification decision D3, whose borrow rule is satisfied by there being one theme. BUG-A3 in [../../yuio-io-source-bugs.md](../../yuio-io-source-bugs.md) shows the per-channel override has never had any effect, and repairing it is what makes the override real.
- **Rejected alternatives:**
  - Keep one process-wide theme — rejected because it cannot satisfy the forced-colour borrow rule and the channel-level override at the same time.
  - Per-channel theme with no destination-level default — rejected because setup's process-wide policy would then have nowhere to live, and two channels on one screen could disagree about the theme.
- **Specialist owner:** implementer; the author owns confirmation.
- **Revisit criterion:** the author declines the recommendation, in which case the channel-level theme override must be documented as process-wide only and BUG-A3's fix narrows accordingly.
- **Dissent (if any):** none. Recommended to the author and not objected to, but not explicitly confirmed; tracked as OI-1.
- **Driven by rounds:** R1, R2
- **Dependent decisions:** D-13
- **Referenced in plan:** Data Model and Persistence, Decomposition and Sequencing, Open Items

### D-10: The manager type is renamed for what it now is, the default destination

- **Question:** does the folded type keep the name `_IoManager`?
- **Decision:** no. It is renamed to name the terminal destination, with the base type named for a destination.
- **Rationale:** after [D-1](#d-1-the-io-manager-becomes-the-default-channels-destination) the type is a destination, and "manager" describes the process-wide singleton it stops being. The type is private, so the rename costs nothing outside the package, while keeping the name costs every future reader the translation.
- **Evidence:** R2's adopted shape; `CLAUDE.md` comment etiquette, which requires comments to describe the current state — a type whose name describes a superseded role forces either stale comments or comments that exist to apologise for the name.
- **Rejected alternatives:**
  - Keep `_IoManager` — rejected because the name would then be the only place in the design still asserting a process-wide manager exists.
- **Specialist owner:** implementer; the author owns confirmation.
- **Revisit criterion:** the author declines the rename.
- **Dissent (if any):** none. Recommended to the author and explicitly confirmed. The name changed twice: first to say "terminal destination", then to say "default destination", once it was settled that the subclass is selected by being the default channel's destination rather than by terminal-ness.
- **Driven by rounds:** R2
- **Dependent decisions:** —
- **Referenced in plan:** Architecture and Integration Points, Open Items

### D-11: One process-wide lock is retained

- **Question:** does per-destination state need per-destination locking?
- **Decision:** no. The single existing re-entrant lock is retained and continues to guard all coordinated output.
- **Rationale:** no call path holds two destination locks at once, so per-destination locks would buy nothing and would introduce a lock-ordering deadlock that does not exist today. Under [D-2](#d-2-no-destination-registry) the race that made locking load-bearing disappears with the lookup it guarded.
- **Evidence:** `concurrency-analyst` claims C-4 and C-22; the existing lock at `yuio/io.py:561`; the discovery notes record no performance budget, benchmark suite, or SLO for output rendering, so there is no threshold contention could be measured against.
- **Rejected alternatives:**
  - Per-destination locks — deferred under the YAGNI rule: no measured contention, no budget, and it invents a deadlock class.
  - A lock-free per-destination state object — rejected because the writes it would have to coordinate are the same writes the existing lock already serialises.
- **Specialist owner:** `concurrency-analyst`
- **Revisit criterion:** measured contention on the existing lock, or a call path that needs two destinations updated atomically.
- **Dissent (if any):** none.
- **Driven by rounds:** R1, R2
- **Dependent decisions:** —
- **Referenced in plan:** Runtime Behavior, Deferred (YAGNI)

### D-12: The crash fix lands on main first and is backported last

- **Question:** which of the recorded defects ship before the break, and in what shape?
- **Decision:** the worker-thread signal defect — one root cause with two recorded symptoms, a crash and an unannounced background thread plus signal-handler replacement — is fixed on the main branch first, early, in its own commit with its own regression tests. The patch release for the currently-shipped line is a separate, final step: a branch cut from the last released tag, carrying a cherry-pick of that fix and nothing else. It is not superseded by the later removal of the string-conversion route.
- **Rationale:** it is a live crash on a Production/Stable package, and its fix site is untouched by the break, so nothing forces it to wait. Shipping a crash fix inside a breaking release makes it indistinguishable from a migration requirement.
- **Evidence:** `risk-analyst` claim C-12, verified; the defect list's own runnable reproductions; the fix site at `yuio/io.py:4636-4643`, which installs the handler and is not deleted or moved by the break beyond the rename in [D-10](#d-10-the-manager-type-is-renamed-for-what-it-now-is-the-default-destination); the defect list's stated reason for keeping fixes out of the break.
- **Rejected alternatives:**
  - Bundle all three P1 defects into the break — rejected because two of them can ship now, and because a fix inside a break cannot be seen as a fix.
  - Treat the specification's registered-factory decision as the fix — rejected because it removes one route into manager construction rather than the defect, and it does not land until the break does.
- **Specialist owner:** `risk-analyst`
- **Revisit criterion:** the fix cannot be made without touching code the break rewrites.
- **Dissent (if any):** none.
- **Driven by rounds:** R1
- **Dependent decisions:** D-13, D-17
- **Referenced in plan:** Outcome, Context, Decomposition and Sequencing, Definition of Done

### D-13: The discarded-theme fix folds into the break

- **Question:** does the discarded theme-argument defect ship ahead of the break like the other two?
- **Decision:** no. Its fix lands inside the break, together with a regression test written against the channel-level context factory.
- **Rationale:** the fix line sits inside the module-level context factory the break deletes, and the channel-level method delegates into that same body, so shipping it early would mean writing the fix twice. The regression test must land with the fix because the argument has never had one.
- **Evidence:** `yuio/io.py:726` sits inside `make_repr_context` at `yuio/io.py:663-731`, which the specification's D25 removes; `yuio/io.py:2805-2821` delegates the channel-level method straight into it; the defect list records that no test passes `theme=` to any of the affected entry points; the test-engineer's sequencing note recommends anchoring the regression test on the channel-level form, which survives the break unchanged.
- **Rejected alternatives:**
  - Ship it early alongside the other two defects — rejected because the fix line disappears in the break, so the work is done twice and the early test becomes dead code.
  - Fix it without a regression test — rejected because the argument was silently discarded for its entire life with full documentation claiming otherwise.
- **Specialist owner:** `risk-analyst`, with `test-engineer` owning the test shape.
- **Revisit criterion:** the break is descoped such that the module-level factory survives.
- **Dissent (if any):** none.
- **Driven by rounds:** R1
- **Dependent decisions:** —
- **Referenced in plan:** Context, Decomposition and Sequencing, Testing Strategy, Definition of Done

### D-14: Spec divergences are reconciled into the spec

- **Question:** the adopted design contradicts the source specification in four places. Where is that recorded?
- **Decision:** originally, in this plan only, as a prerequisite work item. Superseded on the author's instruction: the specification and its companion artifacts were edited to match, and the divergence list became the changelog entry rather than a standing gap.
- **Rationale:** naming the divergences without closing them left the specification as a trap, since it remains the document an implementer reads first and it would have led them into per-use resolution and a classification ladder the design deleted. Editing it needed the author's say-so because the specification is their artifact; once given, reconciling is strictly better than annotating.
- **Evidence:** R2's recorded revisions; the four sites — Primary Flow step 3 and the closing paragraph of T1, both committing to per-use resolution; D6's shared-destination rule and T1's classification, describing grouping the design deletes; D17's "grouping stays internal", which narrows; and F9's resolution, which cites late resolution as preserving existing behaviour when it does not.
- **Rejected alternatives:**
  - Edit the specification in place during synthesis, without asking — rejected at the time because the specification is the author's artifact and a synthesis pass does not overwrite the record it was built from. The author subsequently directed the edit, which is what changed the outcome rather than the reasoning.
  - Leave the divergences implicit and let the code speak — rejected because the specification remains the document an implementer reads first.
- **Specialist owner:** `project-manager`; the author owns the specification.
- **Revisit criterion:** the author asks for the specification to be amended, at which point the work item becomes an edit rather than a record.
- **Dissent (if any):** none.
- **Driven by rounds:** R2
- **Dependent decisions:** —
- **Referenced in plan:** Source Specification, Team Composition and Participation, Architecture and Integration Points, Decomposition and Sequencing, Definition of Done

### D-15: Mocked output streams stop sharing a file descriptor

- **Question:** the test harness's mocked output stream reports a hard-coded file descriptor of `1` for every instance. What replaces it?
- **Decision:** `fileno()` raises `io.UnsupportedOperation`, matching what an in-memory buffer does, so the setup-time grouping exercises its no-descriptor path and mocked buffers stay distinct.
- **Rationale:** with a hard-coded `1`, every mocked buffer looks like one open file, and `os.fstat(1)` inside the test process resolves to the real process standard output, so identity-based tests would pass for the wrong reason. Raising is also the behaviour the grouping code must already handle for real in-memory streams.
- **Evidence:** `test/conftest.py:1204-1205`, re-verified at `HEAD`; `test-engineer` claim C-10; the executed R2 evidence that streams without a file descriptor come out distinct under pairwise comparison (C-25).
- **Rejected alternatives:**
  - Return a per-instance sentinel number — rejected because a bare integer still gets passed to `fstat` and can collide with a real descriptor in the test process.
  - Leave it and only test grouping against real files — rejected because every existing fixture is a mocked buffer, so the wrong-grouping hazard stays live across the whole suite.
- **Specialist owner:** `test-engineer`
- **Revisit criterion:** a test needs a mocked stream that presents a usable descriptor, for example one handed to a subprocess.
- **Dissent (if any):** none.
- **Driven by rounds:** R1
- **Dependent decisions:** D-16, D-17
- **Referenced in plan:** Decomposition and Sequencing, Testing Strategy, Definition of Done

### D-16: Harness changes are additive

- **Question:** how much of the test harness has to change before the feature's central behaviors are observable?
- **Decision:** two new fixtures, both additive. One is a class-local override giving a default channel whose destination differs from the terminal; the other opens a real file and produces a second handle on it via `os.dup`. The autouse fixture keeps its current wiring, and no pseudo-terminal is introduced.
- **Rationale:** the plumbing to separate destinations already exists and is merely unused, so the gap is one fixture combination rather than a rewrite. Changing the autouse fixture's defaults would force a mechanical rewrite of most of a 4600-line test module for no behavioral gain.
- **Evidence:** `test-engineer` claim C-9 and the full test strategy in [test-strategy.md](test-strategy.md); the independent `stdout`/`stderr` fixtures at `test/conftest.py:104-111`, already wired through the manager's `_out_term`/`_err_term`; the class-local override idiom already used four times in `test/test_io.py`; the harness collapse at `test/conftest.py:233-241` and `945-947`; no pseudo-terminal exists anywhere in the repository.
- **Rejected alternatives:**
  - Rewrite the autouse fixture so every test gets separated destinations — rejected because roughly 4600 lines of tests correctly rely on the current wiring.
  - Introduce a pseudo-terminal — deferred under the YAGNI rule: no committed behavior in the specification is observable only on a real terminal.
- **Specialist owner:** `test-engineer`
- **Revisit criterion:** a committed behavior turns out to be observable only on a real terminal.
- **Dissent (if any):** none.
- **Driven by rounds:** R1
- **Dependent decisions:** D-17
- **Referenced in plan:** Decomposition and Sequencing, Testing Strategy, Definition of Done, Deferred (YAGNI)

### D-17: Identity first, then layout state, then suspension

- **Question:** in what order does the break get built?
- **Decision:** the crash fix ships first and separately. Then the harness prerequisites, then destination identity, then theme storage, then layout state, then suspension and progress, then the public surface, then questions, then the subprocess and string-conversion paths, then consumers and documentation.
- **Rationale:** the specification's own dependency fields already encode the order, and the suspension work has no independent mechanism — it reuses the grouping that identity establishes. Harness prerequisites come before the first behavior that has to be observed, or the tests that follow assert against collapsed destinations.
- **Evidence:** `risk-analyst` sequencing conclusion; the specification decision log's dependency fields (D6 to D8 to D17; D4 to D5, D8, D25; D9 to D10 through D13 and D19); the test strategy's conclusion that T2's scoping is testable only once grouping is; [D-12](#d-12-the-crash-fix-lands-on-main-first-and-is-backported-last) and [D-15](#d-15-mocked-output-streams-stop-sharing-a-file-descriptor).
- **Rejected alternatives:**
  - Start at the public surface — rejected because the module attributes and the constructor need a destination to bind to.
  - Start at the question paths — rejected because prompt routing is defined in terms of the default channel's destination, which does not exist as a thing until identity lands.
  - Ship the whole break as one commit — rejected because the crash fix inside it would then wait on the migration.
- **Specialist owner:** `project-manager`
- **Revisit criterion:** a work unit turns out to depend on one scheduled after it.
- **Dissent (if any):** none.
- **Driven by rounds:** R1
- **Dependent decisions:** —
- **Referenced in plan:** Team Composition and Participation, Decomposition and Sequencing

### D-18: A skipped secret question does not print its default

- **Question:** the specification requires a skipped question to report the value used, and separately requires that a secret value never appears in the record. What does the report print when a secret-marked question is skipped and a default is applied?
- **Decision:** it states that a default was applied, names the question and the reason, and does not print the value.
- **Rationale:** the two specification decisions were settled separately and their intersection was never addressed. Read literally, the report writes a secret default into the ordinary destination, which is the leak the secret path exists to prevent. This is the common case rather than a rare one: detected continuous integration suppresses secret prompts by construction, so in the environment most likely to capture output into a log, every secret question is a skipped one.
- **Evidence:** specification decisions D19 and D21 read together; specification decision D15, which makes a detected continuous-integration run skip secret prompts even when a terminal is reachable.
- **Rejected alternatives:**
  - Print the value like any other skipped question — rejected because it writes a secret into the log the report exists to serve.
  - Omit the report entirely for secret questions — rejected for the reason the specification gave when it kept the record for answered secrets: the signal that a step happened is still useful.
- **Specialist owner:** implementer.
- **Revisit criterion:** a caller demonstrates a need to see which of several defaults was applied to a secret-marked question, and accepts the log exposure that implies.
- **Dissent (if any):** none. Found during synthesis and confirmed by the author, who chose this reading over printing the value and over omitting the report. A default can itself be a real credential read from the environment, so treating it as non-secret because the caller wrote it was rejected.
- **Driven by rounds:** — (found during synthesis)
- **Dependent decisions:** —
- **Referenced in plan:** Runtime Behavior, Decomposition and Sequencing, RAID Log, Security Posture, Definition of Done, Open Items

### D-24: The channel constructor is typed rather than absorbing keywords

- **Question:** the runtime constructor takes arbitrary keywords and stores them in a dictionary, with the real signature declared for type checkers only. Removing an argument from that declaration leaves the runtime accepting it silently. Does the break produce an error or silence?
- **Decision:** an error. The constructor is retyped with real named parameters rather than a keyword catch-all, so a call passing a removed argument fails at the call rather than being absorbed and ignored.
- **Rationale:** a clean break that produces silence is worse than either alternative. A caller who kept a removed argument gets no error, no warning, and no effect, and their output quietly goes to the wrong destination or ignores their formatting. The whole justification for shipping without a compatibility layer is that callers get told clearly and once; a silent no-op withholds exactly that. Retyping also removes the split between a declaration checkers see and a definition that runs, which is what allowed the two to drift apart in the first place.
- **Evidence:** implementation planning review. The current runtime constructor stores whatever it is given in a keyword dictionary while the true signature is declared in a type-checking-only branch (`yuio/io.py:2254-2272`), so a removed keyword would be accepted at runtime and rejected only by a checker the caller may not run. The same dictionary is what the formatting overrides are read back out of, so it is being reshaped by this change regardless.
- **Rejected alternatives:**
  - Keep the catch-all and rely on the type checkers to flag removed arguments — rejected because a library cannot assume its callers run a type checker, and three of them are in use here precisely because their answers differ.
  - Keep the catch-all but raise on any unrecognised keyword — rejected as a hand-written reimplementation of what a typed signature does for free, with a second place to keep the argument list current.
- **Specialist owner:** implementer
- **Revisit criterion:** a subclass needs to accept keywords the base class does not know about, which the current shape allows and a typed signature does not.
- **Dissent (if any):** none recorded.
- **Driven by rounds:** — (raised in the post-plan review)
- **Dependent decisions:** —
- **Referenced in plan:** Implementation Approach, Decomposition and Sequencing, Definition of Done
