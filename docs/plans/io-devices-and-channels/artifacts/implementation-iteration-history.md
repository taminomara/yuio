# Implementation Iteration History: IO Channels and Shared Destinations

Round-by-round record of the specialists engaged, the claims they raised, and how each was resolved. Decisions live in [implementation-decision-log.md](implementation-decision-log.md); the plan lives in [../feature-implementation-plan.md](../feature-implementation-plan.md).

Size classification: **medium** — five modules inside one package, no cross-service work, a small security surface via secret prompts, a breaking public API. Team cap 5, round cap 2.

## R1

- **Specialists engaged:** `test-engineer`, `concurrency-analyst`, `risk-analyst`, `junior-developer`. Launched in parallel with domain-scoped briefs. The structural, behavioral, and software architects were deliberately not re-engaged: their output from the architecture pass that preceded this plan is current and was supplied to the team as input instead.
- **New input provided:** `.discovery-notes.md`; the feature specification and its three companion artifacts; the separately-recorded defect list at `../../yuio-io-source-bugs.md`; and the architecture pass's conclusions on sequencing.

### Claim ledger

| # | Claim | Raised by | State | Spec-maturity |
|---|---|---|---|---|
| C-1 | Both the process-wide theme and the single render context are seeded from one terminal captured at manager construction. Nothing in D6, D8, D17, T1 or T2 says what seeds them once destinations are per-channel, so the internal shape of the change is undetermined. | junior-developer | Evidenced — `yuio/io.py:4547-4555`, verified | spec-level |
| C-2 | T3's lazy-attribute machinery defers something that costs nothing. Channel construction is a dict assignment, and the module already builds two public singletons at import. The cost paid is weakened typo detection for every caller. | junior-developer | Evidenced — `yuio/io.py:2270-2274`, `2824`, `1516`, verified | T#-contradiction (T3) |
| C-3 | The destination-group lookup-or-create is the single point every other guarantee in T1/T2 rests on, and must be atomic under the existing lock. Two threads resolving what should be one destination could otherwise create two divergent state objects. | concurrency-analyst | Evidenced — `yuio/io.py:562-569` as the precedent pattern | plan-level |
| C-4 | Per-destination locks are unnecessary and harmful. No call path holds two destination locks at once, and introducing them invents a lock-ordering deadlock that does not exist today. | concurrency-analyst | Evidenced — `yuio/io.py:555`, `3124-3134` | plan-level, YAGNI candidate |
| C-5 | The default channel has no name in any artifact, and whether it is the same object as the standard-error channel is unstated. Both readings are defensible and they are different libraries. | junior-developer | Evidenced — spec User Interactions, migration table | spec-level |
| C-6 | The standard-stream channels fall into neither category of the resolution rule, which names only the default channel and channels constructed with an explicit destination. | junior-developer | Evidenced — spec Primary Flow step 3, T1 | spec-level |
| C-7 | What a destination-less suspender suspends is unstated, while T2 scopes suspension to destinations. The class is public and drives the question flow. | junior-developer | Evidenced — `yuio/io.py:2855`, `2861` | spec-level |
| C-8 | The fates of the global terminal accessor and of the terminal argument to global setup are absent from a table that calls itself the authoritative record of surface changes. | junior-developer | Evidenced — `yuio/io.py:517`, `581-592` | spec-level |
| C-9 | The harness fix is additive rather than a rewrite. Independent buffers for the standard streams already exist and are dormant; the genuine gap is one new fixture following an idiom the suite already uses four times. | test-engineer | Evidenced — `test/conftest.py` | plan-level |
| C-10 | Every mocked output stream reports the same hard-coded file descriptor, so under T1's file-identity stage all in-memory buffers would appear to share one identity. | test-engineer | Evidenced — `test/conftest.py:1204-1205`, verified | plan-level |
| C-11 | The export-consistency test is one-directional: it detects public names missing from the export list but never notices a removal. | test-engineer | Evidenced — `test/test_public_exports.py:25-45`, verified | plan-level |
| C-12 | The defect whose fix line sits inside the function D25 deletes should be folded into the break rather than shipped first; the two remaining defects have a fix site the break does not touch and are correctly sequenced first. | risk-analyst | Evidenced — `yuio/io.py:663-731`, `725`, `2805-2812`, verified | plan-level |
| C-13 | A major version bump is already committed independently of this feature: three breaking changes are recorded as unreleased. The feature joins a break rather than causing one. | risk-analyst | Evidenced — `CHANGELOG.md` unreleased section, verified | plan-level |
| C-14 | Ninety-day churn in the primary target is not generic maintenance. Three unreleased changes landed in the exact subsystem this restructures, none exercised by any released consumer. | risk-analyst | Evidenced — `git log`, `CHANGELOG.md` | plan-level |
| C-15 | The claim that per-use destination resolution preserves existing behavior is wrong. Current resolution is late but cached once at manager construction, so per-use resolution is a behavior change and a larger item. | junior-developer | Evidenced — `yuio/io.py:826-841` against `4540-4547` | plan-level |
| C-16 | The bundled agent-reference surface is roughly two and a half times the recorded estimate, and those files are mid-edit in the working tree. | junior-developer | Evidenced — repo-wide grep, `git status` | plan-level |
| C-17 | The formatting-context factory name exists on three types across two layers; the removal is scoped to one of them and the artifacts do not say so. | junior-developer | Evidenced — `yuio/io.py:663`, `2805`, `yuio/widget.py:1079`, verified | plan-level |
| C-18 | The migration guide has no publication target, since the table lives outside the documentation build. | junior-developer | **Disputed** — the supporting premise ("no changelog anywhere in the repo") is false; `CHANGELOG.md` exists and was read directly. The narrower concern stands. | plan-level |
| C-19 | The unsynchronized canvas-width read is benign staleness with a direct precedent already triaged the same way in this codebase, not corruption. Out of scope, and incidentally tightened by C-3. | concurrency-analyst | Evidenced — `yuio/io.py:735`, precedent in the defect list | plan-level, YAGNI candidate |
| C-20 | The out-of-scope boundary on concurrent questions holds for interactive rendering but not for suspend-counter composition, which T2 itself requires. It reduces entirely to C-3. | concurrency-analyst | Evidenced — `yuio/io.py:1586`, `yuio/exec.py:394` | plan-level |

### Spec-maturity gate

**Not tripped.** One T#-contradiction (C-2) from one specialist, against a threshold of two from two distinct specialists. Six `spec-level` findings, but all from one specialist, against a threshold of five from three distinct specialists. One detailed reviewer is not a spec-immaturity signal, so the gate correctly does not fire and no facilitation pass was made. The `spec-level` findings route through the normal Open Questions loop instead.

### Open Questions

| ID | Question | From | Resolution source |
|---|---|---|---|
| OQ-1 | What seeds the process-wide theme and the render context once the terminal stops being process-wide? | C-1 | escalated to user |
| OQ-2 | Keep T3's lazy attributes, or construct them eagerly with late destination resolution? | C-2 | escalated to user |
| OQ-3 | What is the default channel called, and is it the same object as the standard-error channel? | C-5 | escalated to user |
| OQ-4 | What does a destination-less suspender suspend? | C-7 | escalated to user |
| OQ-5 | Do the standard-stream channels re-resolve their destination per use? | C-6, C-15 | folded into OQ-2 |
| OQ-6 | Do the global terminal accessor and the terminal argument to global setup survive? | C-8 | evidence + recommendation |
| OQ-7 | Which defect fixes ship before the break? | C-12 | evidence — resolved |
| OQ-8 | Where does the migration guide get published? | C-18 | evidence — resolved |

### Resolved without escalation

- **OQ-7** by evidence: the fix line for the discarded-argument defect sits inside the function the break deletes, and the channel-level method delegates straight into that same body. The two remaining defects have a fix site the break never touches. Split the sequencing accordingly rather than treating the three alike.
- **OQ-8** by evidence: the premise was false. A changelog exists and is the publication target; the residual work is naming it in scope, not inventing a destination.
- The formatting-context factory name collision (C-17), the understated documentation surface (C-16), the mis-stated preservation claim (C-15), the export test's one-directionality (C-11), and the mocked-stream identity collision (C-10) are all correctable in the plan without a behavioral decision.

### Next-step recommendation

**Continue iterating.** Four Open Questions are `spec-level` or a `T#`-contradiction and require the author's judgment; the rest are resolved or resolvable in the plan.

- **Decisions produced:** D-12, D-13, D-15, D-16, D-17, D-19, D-20, D-21, D-22, D-23 — settled on this round's evidence and committed at synthesis. D-1, D-4, D-5, D-7, D-8, D-9, D-11 were opened here as escalated Open Questions or specialist claims and settled in R2. See [implementation-decision-log.md](implementation-decision-log.md).
- **Changed in plan:** — (the plan was first written at synthesis). This round's findings determined its Testing Strategy, Decomposition and Sequencing, and RAID Log sections.

## R2

- **Specialists engaged:** `concurrency-analyst`, re-engaged for one focused re-check of the registry under a revised shape. No other specialist was re-run; the round was driven by author decisions on the four escalated Open Questions, and by three design revisions the author proposed in response.
- **New input provided:** the author's answers to OQ-1 through OQ-4, plus three successive revisions of the internal shape, each tested before adoption.

### How the design moved

The round did not settle the escalated questions as posed. The author replaced the proposed shape twice, and each replacement removed machinery rather than adding it.

1. **Manager folds into the destination.** Rather than one destination class holding all five migrated fields, split by relevance: a base holding the terminal, the theme and the heading flag, and a specialised subclass adding the render context, suspension, tasks and the background thread. The terminal destination *is* the subclass. This answered the theme-and-render-context question that had been escalated, and it collapses the three terminals the manager holds today into one per destination.
2. **The registry is deleted.** The author objected that a keyed cache whose behaviour depends on classification is a source of surprise. Testing supported dropping it: keying on the terminal type fails even the easy case, because two terminals built over one stream are never equal (a fresh closed input stream is substituted each time), so it cannot dedup anything. The adopted model wires a shared state object into the built-in channels and gives user-constructed channels their own.
3. **Channels bind at setup, not per use.** The author observed that the streams are inspected once at setup and wrapped afterwards, so a channel writes to the stream captured then. Confirmed against the existing accessors and the test harness, both of which already capture before constructing. This removes the grouping cache, its invalidation, and the per-message identity check.

### Claim ledger

| # | Claim | Raised by | State | Spec-maturity |
|---|---|---|---|---|
| C-21 | The base/subclass split introduces no new race, provided classification and lookup remain one atomic step. It does introduce a call-site requirement: resolving once and later calling a subclass-only method risks failing if the destination rebinds. | concurrency-analyst | Evidenced | plan-level |
| C-22 | Under the adopted no-registry model the load-bearing lookup-or-create race disappears entirely, because there is no lookup. | derived from C-3 | Evidenced | plan-level |
| C-23 | Keying destinations on the terminal type cannot work. Two terminals over one stream compare unequal, so it dedups nothing. | author's proposal, tested | Evidenced — executed | plan-level |
| C-24 | Wiring a built-in channel statically to the terminal destination sends its bytes to the terminal device, so redirecting that stream would stop working. Where bytes go and which layout state applies are separate concerns. | derived, on author challenge | Evidenced | plan-level |
| C-25 | Pairwise open-file comparison resolves every redirection shape correctly, including both standard streams merged to one file. It needs no hashable key, so it suits a fixed set of built-ins where a registry does not. | derived, tested | Evidenced — executed across three redirection shapes | plan-level |
| C-26 | Progress rendering must not survive redirection of the stream it follows. When streams are redirected the process cannot assume it owns the terminal, and drawing progress onto a terminal another process may be using is worse than losing it. Secret prompts remain the deliberate exception. | author | Evidenced — author's reasoning, consistent with current gating | plan-level |
| C-27 | A destination-less suspender scoping to the default channel is coherent once progress follows that same channel, because a redirected default channel means nothing is rendering to corrupt. The apparent conflict with the subprocess path was an artefact of mixing two packages. | derived, resolved | Evidenced | plan-level |
| C-28 | Binding channels at setup contradicts three places that commit to per-use resolution. | derived | Evidenced | spec-level |

### Resolutions

| ID | Resolution | Source |
|---|---|---|
| OQ-1 | Superseded. The base and subclass split answers it: the base owns the terminal and the theme, the subclass owns the render context. | author design |
| OQ-2 | Lazy module attributes stand. T3 is retained; the contradiction against it is withdrawn. | author input |
| OQ-3 | The standard-error channel *is* the default channel, one object. | author input |
| OQ-4 | A destination-less suspender scopes to the default channel's destination, which is coherent under the progress decision recorded as C-26. | author input, plus C-27 |
| New | No registry. Built-ins share a state object; user channels are independent. Grouped once at setup by pairwise open-file comparison. | author design, tested |
| New | Channels bind to the streams captured at setup. Rebinding the process streams afterwards does not move them. | author design, verified against existing accessors and harness |

### Spec revisions this round requires

The adopted design contradicts the source specification in four places. These are recorded here rather than edited, because the specification is the author's artifact and this stage does not rewrite it.

- Primary Flow step 3, and the closing paragraph of T1, both commit to per-use destination resolution.
- D6's shared-destination rule and T1's classification describe a grouping this design deletes.
- D17's "grouping stays internal" narrows to "the built-ins share; user channels are what the caller made."
- F9's resolution cites late resolution as preserving existing behaviour.

### Next-step recommendation

**Go to synthesis.** No Open Questions remain. The specification revisions above are carried into the plan as a prerequisite work item rather than as unresolved questions.

- **Decisions produced:** D-1, D-2, D-3, D-4, D-5, D-6, D-7, D-8, D-14 — the author's answers and the three design revisions. D-9 and D-10 were recommended by the project-manager on this round's shape and flagged to the author without objection; D-11 was re-confirmed here after the re-check. See [implementation-decision-log.md](implementation-decision-log.md).
- **Changed in plan:** — (the plan was first written at synthesis). This round determined its Outcome, all four Implementation Approach subsections, Decomposition and Sequencing, Deferred (YAGNI), and Open Items.
