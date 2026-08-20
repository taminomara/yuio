# Work Items — IO Channels and Shared Destinations

Derived from [feature-implementation-plan.md](feature-implementation-plan.md), which restructures `yuio.io` so a channel owns where its messages go and formatting state follows the destination rather than the process. Work items are numbered `W-N` for cross-reference only. `Depends on` lines refer to other work items in this file.

Thirty-three items, one of which needs a human. They appear in dependency order: no item appears before something it depends on.

Two sequencing facts govern the order and are easy to break by reordering. **The crash fix lands on `main` first (W-2) and is backported and released last (W-33)**, so the cherry-pick carries a change that has been exercised. The backport must be cut from the last released tag, never from `main`, because `main` already carries three unreleased breaking changes in this same subsystem. And **W-20 must land after W-12 and before W-28**: the discarded-theme regression test has to be written against the channel-level formatting-context factory so it survives the module-level factory's removal, and the private helper W-20 leaves standing is what keeps string conversion working until W-28 deletes it.

## Shared reference artifacts

These apply across many work items. Each item's own **References** block names the sections it needs; these are cited once here rather than restated in full each time.

- **Behavioural contract** — [feature-specification.md](feature-specification.md). Thirty decisions written `D1`–`D30`. Its surface-change table under [User Interactions](feature-specification.md#user-interactions) is the authoritative record of what changes on the public surface and doubles as the migration guide.
- **Load-bearing mechanics** — [artifacts/feature-technical-notes.md](artifacts/feature-technical-notes.md). Three notes the implementation must honour: `T1` on grouping the built-in channels at setup, `T2` on suspension and progress clearing scoped to a destination, `T3` on keeping lazy module attributes visible to type checkers.
- **Out-of-scope defects** — [../yuio-io-source-bugs.md](../yuio-io-source-bugs.md). Nine defects with `file:line` citations; the three marked P1 carry runnable reproductions. Two of the nine are handled here by sequencing; the other seven stay out of scope and must not be bundled.
- **Comment etiquette** — [CLAUDE.md](../../../CLAUDE.md), binding on every line of code this work produces. Implementation detail belongs in code comments rather than docstrings, comments describe the current state only, and no transient identifiers — specification decisions, technical notes, work-item names — appear in code at all.

Decisions are cited as `See plan: D-N` for implementation decisions and `See spec: D-N` for specification decisions, restated inline rather than linked, so a work item reads without opening the planning records.

## W-1 — Citation and branch preflight

**Summary.** Re-check every `file:line` anchor the planning inputs rely on against `HEAD`, correct any drift in place, and confirm the tree is green before a single edit lands. The primary target is also the most-churned file in the package over ninety days, and three of those commits landed in the exact subsystem being restructured, so the anchors this work depends on were written against a moving target. See plan: D-23.

**Description.**
1. Re-resolve the anchors the later items depend on and correct any that have moved. Spot-checked at the time of writing: the output manager, the discarded-theme rebind in the formatting-context factory, the two original-stream accessors, the editor's two-stream pinning in `yuio/io.py`, the string-conversion entry point in `yuio/string.py`, and the harness capture in `test/conftest.py` (cited one line off).
2. Cut the break branch from `main`. W-2 does **not** come from this branch.
3. Record that `poe test` is green on an untouched tree, so any later failure is attributable.
4. Confirm no per-use-resolution or classification-ladder language survives in the specification outside rejected-alternative records, where it is correct to keep.

**References.**
- **Spec section** — [feature-specification.md](feature-specification.md), for the anchors cited throughout.
- **Mechanics** — [artifacts/feature-technical-notes.md](artifacts/feature-technical-notes.md).
- **Defect list** — [../yuio-io-source-bugs.md](../yuio-io-source-bugs.md), whose own header warns that its line numbers drift.

**Tests.**
- No new tests. `poe test` on an untouched tree, recorded.

**Acceptance criteria.**
- [ ] Every anchor the later work items rely on resolves to the construct it names.
- [ ] Drift is corrected in place rather than worked around.
- [ ] `poe test` is green on an untouched tree, and the result is recorded.

**Depends on.** `None.`

## W-2 — Worker-thread crash fix on `main`

**Summary.** Stop signal installation and background-thread start from happening when the output layer is first touched off the main thread. Lands on `main` and the break branch, with regression tests. It is **not** released here — the patch release for the currently-shipped line is W-33, deliberately scheduled last so the cherry-pick carries a fix that has been exercised rather than one maintained on a parallel branch. See plan: D-12.

**Description.**
1. Scope the fix to **manager construction**, not to string conversion. The crash is not specific to converting a value to a string: the manager is built lazily on first use, so any first touch of the output layer from a worker thread raises. A plain message call does it, verified.
2. Make construction safe off the main thread. Installing a signal handler outside the main thread raises, which is the crash; starting a background thread as a side effect of first use is the second symptom of the same root cause.
3. Land it early on `main` so everything after it is built on a fixed base, and so the later cherry-pick is a known-good change rather than an untested one.

**Note on scope boundary.** Two of the nine recorded defects are handled by this plan, this being both of them — one root cause, two symptoms. The remaining seven stay out of scope and must not be bundled.

**Note on why W-28 does not supersede this.** String conversion is the most surprising route to the crash, not the only one. W-28 removes that route and leaves the hazard, so this fix is needed in its own right and must not be dropped on the assumption that W-28 covers it.

**References.**
- **Defect list** — [../yuio-io-source-bugs.md](../yuio-io-source-bugs.md), the two P1 entries covering the worker-thread crash and the unannounced thread plus handler replacement. Both carry runnable reproductions covering two distinct routes to construction; build the regression tests from them directly.
- **Spec section** — [feature-specification.md#coordinations](feature-specification.md#coordinations), the string-conversion row, for why this fix and the later factory slot are independent.

**Tests.**
- Unit: converting a lazily formatted value to a string inside a thread pool must not raise.
- Unit: a plain message call as the first touch of the output layer, inside a thread pool, must not raise. This is the route W-28 does not close, and without this test the fix could be scoped too narrowly and still pass.
- Unit: a thread-count and signal-disposition snapshot taken before and after a main-thread first touch must be unchanged.

**Acceptance criteria.**
- [ ] The fix sits at manager construction, not at string conversion.
- [ ] Both routes to construction have a regression test built from their reproduction.
- [ ] `main` and the break branch carry the fix; no release is cut here.

**Depends on.** `W-1`.

## W-3 — Mocked output streams stop sharing a file descriptor

**Summary.** Every mocked output stream in the harness currently reports the same hard-coded file descriptor, so two unrelated buffers look like the same open file. Until that is fixed, every grouping assertion in this feature passes for the wrong reason. Additive: no existing test changes behaviour. See plan: D-15, D-16.

**Description.**
1. In `test/conftest.py`, stop the mocked output stream from reporting a fixed descriptor for every instance. Raising the standard unsupported-operation error is the honest answer, since an in-memory buffer has no descriptor.
2. Confirm the existing suite is unaffected. Nothing currently depends on the fixed value.

**Note on why this is first among the harness items.** The grouping rule compares built-in streams by the operating system's same-open-file test. With every mock reporting descriptor one, two unrelated buffers compare as one place, so a test asserting they group would pass whether or not the production code works.

**References.**
- **Mechanics** — [artifacts/feature-technical-notes.md#t1-grouping-the-built-in-channels-at-setup](artifacts/feature-technical-notes.md#t1-grouping-the-built-in-channels-at-setup), which defines the comparison and states that a stream with no descriptor is its own place.

**Tests.**
- Unit: two independently constructed mocked output streams do not compare as the same open file; one compared against itself does.

**Acceptance criteria.**
- [ ] Mocked output streams no longer report a shared descriptor.
- [ ] The existing suite is green with no assertion changes.

**Depends on.** `W-1`.

## W-4 — Real-file fixture producing two handles on one file

**Summary.** A fixture that opens one file under a temporary path and produces a second handle onto it. This is the only integration-level fixture the feature needs, and it exists for one redirection shape: both standard streams merged into a single file. No pseudo-terminal is introduced anywhere. See plan: D-16.

**Description.**
1. Add a fixture yielding two handles onto one file, plus a third handle onto a different file for the contrast case.
2. Keep it available to the Linux, macOS, and Windows legs.

**Note on why real files are needed at all.** Once mocked streams stop reporting descriptors (W-3), they can only ever demonstrate the *non-sharing* side of grouping. Real files are the only way to test the sharing side, for any redirection shape — which makes this fixture more load-bearing than its size suggests.

**References.**
- **Mechanics** — [artifacts/feature-technical-notes.md#t1-grouping-the-built-in-channels-at-setup](artifacts/feature-technical-notes.md#t1-grouping-the-built-in-channels-at-setup).
- **Spec section** — [feature-specification.md#edge-cases-and-failure-modes](feature-specification.md#edge-cases-and-failure-modes), the row covering both streams redirected into one file.

**Tests.**
- Unit: the two handles compare as the same open file; each compares as a different open file from the third.

**Acceptance criteria.**
- [ ] The fixture produces two handles onto one file and one onto another.
- [ ] It runs on all three platform legs.
- [ ] No pseudo-terminal infrastructure is added.

**Depends on.** `W-1`.

## W-5 — Three-legs fixture: terminal, default channel, standard streams

**Summary.** A class-local fixture letting a test choose whether the default channel's destination is the same buffer as the terminal or a separate one, so the three legs are independently observable. This closes the highest-likelihood risk in the plan: the harness currently routes almost every output assertion through the terminal buffer, so a regression swapping one destination for another would pass silently. Additive — the shared autouse fixture keeps its shape, so no existing assertion is repointed. See plan: D-16.

**Description.**
1. Add a class-local fixture exposing three independently observable legs: the terminal, the default channel's destination, and the standard streams.
2. Follow the override idiom the suite already uses in several test classes rather than inventing a new one.
3. Leave the shared autouse fixture alone. Repointing existing assertions is not in scope and would obscure which failures are real.

**References.**
- **Mechanics** — [artifacts/feature-technical-notes.md#t1-grouping-the-built-in-channels-at-setup](artifacts/feature-technical-notes.md#t1-grouping-the-built-in-channels-at-setup).

**Tests.**
- Unit: a write on each leg lands in that leg's buffer and in neither of the other two.

**Acceptance criteria.**
- [ ] A test can make the default channel's destination differ from the terminal.
- [ ] All three legs are separately assertable.
- [ ] No existing test's assertions are repointed.

**Depends on.** `W-3`.

## W-6 — Destination types and setup-time grouping of the built-ins

**Summary.** The process-wide output manager folds into a two-level destination type and is renamed for what it now is. A base type carries the terminal, the theme reference, and the heading-separation flag; a subclass adds the render context, suspension, the task tree, the background thread, the signal handler, and the exit hook. Exactly one instance of the subclass exists — the destination the default channel points at — and it is selected by *being* that destination rather than by terminal-ness. At setup the built-in streams are compared pairwise by the operating system's same-open-file test. No registry, no hashable key, no cache, no invalidation. See plan: D-1, D-2, D-3, D-10, D-11.

**Description.**
1. Introduce the base destination type and the subclass, folding the manager's fields into them by relevance: a destination that merely receives text needs capabilities, a theme reference, and a heading flag, and nothing else.
2. Select the subclass by identity with the default channel's destination, never by asking whether a stream is a terminal.
3. At setup, compare the built-in streams pairwise; matching streams share one state object. A caller-constructed channel gets its own and shares with nothing.
4. Retain the single re-entrant process-wide lock. Per-destination locks are deferred: no call path holds two, and adding them would invent a lock-ordering deadlock that does not exist today.

**Note on why terminal-ness must not select the subclass.** The interactive entry points build a formatting context over a terminal on every call. If terminal-ness selected the subclass, every prompt would construct one, starting a background thread and installing a signal handler each time — which is precisely the symptom W-2 exists to fix, reintroduced by the design.

**References.**
- **Mechanics** — [artifacts/feature-technical-notes.md#t1-grouping-the-built-in-channels-at-setup](artifacts/feature-technical-notes.md#t1-grouping-the-built-in-channels-at-setup).
- **Spec section** — [feature-specification.md#terms](feature-specification.md#terms) for the vocabulary; [feature-specification.md#edge-cases-and-failure-modes](feature-specification.md#edge-cases-and-failure-modes) for the grouping outcomes.

**Tests.**
- Unit: both standard streams on the terminal group as one state object.
- Integration: both redirected into one file group as one, using the real-file fixture.
- Unit: one redirected and one not group as two.
- Unit: descriptor-less streams are always distinct; two different terminals are distinct.
- All assertions on state-object identity, not on a private comparison helper's return value.

**Acceptance criteria.**
- [ ] Exactly one instance of the subclass exists, and it is the default channel's destination.
- [ ] A caller-constructed channel over a terminal gets the base type, not the subclass.
- [ ] Grouping is computed once and holds across all three redirection shapes.
- [ ] One process-wide lock; no per-destination locks introduced.

**Depends on.** `W-3`, `W-4`, `W-5`.

## W-7 — A channel keeps the stream it was bound to at setup

**Summary.** Built-in channels bind to the streams captured at setup and never re-resolve, so rebinding a process stream afterwards does not move them. This matches what the code already does — the original-stream accessors return captures, and the harness sets those captures before constructing the manager — so no capture pattern the package supports is lost. See plan: D-4.

**Description.**
1. Bind the built-in channels at setup, in the same step that captures and groups the streams, and before wrapping them.
2. Do not re-resolve on the message path. There is nothing to look up.
3. Document, in the changelog rather than in code comments, that reassigning a process stream after setup no longer moves yuio's channels.

**Note on why this is not a behaviour change.** Resolution today happens once when the output manager is built, not per call. An earlier reading treated per-use resolution as preserving current behaviour; it does not — it would have been the change.

**References.**
- **Spec section** — [feature-specification.md#how-a-message-reaches-its-destination](feature-specification.md#how-a-message-reaches-its-destination), step 3.
- **Mechanics** — [artifacts/feature-technical-notes.md#t1-grouping-the-built-in-channels-at-setup](artifacts/feature-technical-notes.md#t1-grouping-the-built-in-channels-at-setup).

**Tests.**
- Unit: reassign the live process stream after setup, write through the built-in channel, and assert the write still lands in the originally captured buffer.
- Unit: the grouping computed at setup is unchanged by that reassignment.

**Acceptance criteria.**
- [ ] Built-in channels bind once, at setup, before wrapping.
- [ ] Nothing re-resolves a destination on the message path.
- [ ] A stream reassigned after setup does not move any channel.

**Depends on.** `W-6`.

## W-8 — Heading separation scoped to the destination

**Summary.** The heading-separation flag moves off the process-wide manager and onto the base destination, so a heading gains a blank line above it only on evidence of prior output *to that same destination*. This is the first of the three problems the outcome names, and the defect that started the whole feature. See spec: D8.

**Description.**
1. Move the flag onto the base destination.
2. Emit a heading's leading separator from that destination's flag, and reset the flag on that destination only.
3. Two built-in channels resolving to one destination share the flag; two resolving to different destinations do not.

**References.**
- **Spec section** — [feature-specification.md#how-a-message-reaches-its-destination](feature-specification.md#how-a-message-reaches-its-destination), step 5; [feature-specification.md#edge-cases-and-failure-modes](feature-specification.md#edge-cases-and-failure-modes).
- **Mechanics** — [artifacts/feature-technical-notes.md#t1-grouping-the-built-in-channels-at-setup](artifacts/feature-technical-notes.md#t1-grouping-the-built-in-channels-at-setup).

**Tests.**
- Unit: write to one destination, emit a heading on another, assert no separator was added.
- Integration: two built-in channels on one open file do share separation state.
- Unit: two on different destinations do not.
- Unit: a descriptor-less stream never inherits another's flag.

**Acceptance criteria.**
- [ ] Heading separation depends only on prior output to the same destination.
- [ ] Redirecting one stream does not change heading appearance on another.

**Depends on.** `W-6`.

## W-9 — Caller-constructed channels keep independent layout state

**Summary.** Two channels the caller constructed against one open file do not share layout state, so their headings separate independently. This is the promise that justifies deleting the registry, and nothing else asserts it. See plan: D-2.

**Description.**
1. Confirm a caller-constructed channel always receives its own state object, whatever it points at.
2. Contrast against the built-in pair on the same file, which does share.

**Note on the accepted cost.** This is the one case the no-registry design gives up: two channels the caller built at one place will separate headings independently. The specification already declines to make that case coherent — the caller owns any destination it supplies, including opening, flushing, and closing it — and the cost is a blank line, not corruption.

**References.**
- **Spec section** — [feature-specification.md#edge-cases-and-failure-modes](feature-specification.md#edge-cases-and-failure-modes), the row on two caller-constructed channels pointing at one place.
- **Mechanics** — [artifacts/feature-technical-notes.md#t1-grouping-the-built-in-channels-at-setup](artifacts/feature-technical-notes.md#t1-grouping-the-built-in-channels-at-setup).

**Tests.**
- Integration: two channels over two handles on one real file; write through one, emit a heading through the other, assert no separator was inherited.
- Integration: the built-in pair on the same file does share, as the contrast.

**Acceptance criteria.**
- [ ] Caller-constructed channels never share state, including at one place.
- [ ] The built-in contrast case still shares.

**Depends on.** `W-8`.

## W-10 — Windows console grouping check

**Summary.** Verify manually, on a Windows console, that the standard output and error channels share one state object — observed as heading separation carrying across them. **This is the only item on the list that needs a human.** No committed fixture can produce a console handle on a continuous-integration runner, and a test reading the job's own streams would be testing pipes while appearing to test consoles. See plan: D-3.

**Description.**
1. On a Windows console, run a program that writes through the standard output channel, then emits a heading through the standard error channel.
2. Confirm the separator appears, which shows the two resolved to one destination.
3. Record the verdict against the plan's open item.
4. If it fails, the contained remedy is a short-circuit treating two terminals as one place before the identity comparison. Adopting it reopens the grouping decision.

**Note on why this is not automatable here.** Identity data for console handles is less reliable on Windows than for real files, which is why the specification's earlier design tested terminal-ness first. The failure this guards against is a *missing blank line*, not an error, so a suite without this check passes on a broken platform — and a runner test that quietly skips is no better than no test.

**References.**
- **Mechanics** — [artifacts/feature-technical-notes.md#t1-grouping-the-built-in-channels-at-setup](artifacts/feature-technical-notes.md#t1-grouping-the-built-in-channels-at-setup), which accepts this platform question rather than closing it.
- **Spec section** — [feature-specification.md#edge-cases-and-failure-modes](feature-specification.md#edge-cases-and-failure-modes).

**Tests.**
- Manual, on a Windows console. Not automatable with any committed fixture.

**Acceptance criteria.**
- [ ] The check has been run on a real Windows console and the verdict recorded.
- [ ] If it failed, the short-circuit remedy is applied and the grouping decision reopened.

**Depends on.** `W-8`.

## W-11 — Process-wide theme and forced colour on every destination

**Summary.** One process-wide theme instance, derived from the default destination's terminal; destinations hold no theme of their own. Explicit colour applies to every destination, using the globally resolved depth and the probed terminal theme when one exists and a defined default otherwise, while unicode support still comes from each destination's own encoding. See plan: D-9.

**Description.**
1. Derive the one theme from the default destination's terminal when the output machinery is first built.
2. Keep the forced-colour path honouring environment and flag overrides for non-terminals once each destination builds its own terminal.
3. Leave unicode support per destination — decoration lookup already takes that flag from the terminal at call time, so destinations with different unicode support get different decorations from one theme.

**Note on why the theme did not move.** An earlier reading held that a single process-wide theme could not express the forced-colour borrow alongside the per-channel override. It can: the borrow *is* using the one theme, and a channel override is a formatting setting orthogonal to destinations. Storing a theme per destination would add a capability nothing asks for.

**References.**
- **Spec section** — [feature-specification.md#edge-cases-and-failure-modes](feature-specification.md#edge-cases-and-failure-modes), the two colour rows; [feature-specification.md#coordinations](feature-specification.md#coordinations), the capability-probing row.

**Tests.**
- Unit: forced colour on a non-terminal destination renders with the process-wide theme.
- Unit: with nothing probed, the defined default theme is used.
- Unit: plain output when colour is not explicitly requested and the destination is not a terminal.

**Acceptance criteria.**
- [ ] One theme instance for the process; destinations carry no theme field.
- [ ] Forced colour reaches non-terminal destinations with a defined depth and theme.
- [ ] Unicode support is still per destination.

**Depends on.** `W-6`.

## W-12 — The theme override actually takes effect

**Summary.** The documented per-channel and per-call theme override stops being silently discarded. A single unconditional rebind of the local before the parameter is read makes the global theme always win, so the override has never had any effect on any path that accepts it. Folds into the break rather than shipping separately, because the fix line sits inside the function a later item deletes. See plan: D-13.

**Description.**
1. Honour the passed theme instead of overwriting it with the global one.
2. Write the regression test against the **channel-level** formatting-context factory, not the module-level one, so it survives that factory's removal in W-20.

**Note on why this does not ship early.** The two crash symptoms in W-2 have a fix site the break never touches, so shipping them alone reduces risk. This one's fix line is inside the module-level factory that W-20 removes, so shipping it separately would be work deleted weeks later and a changelog entry superseded in the same cycle.

**References.**
- **Defect list** — [../yuio-io-source-bugs.md](../yuio-io-source-bugs.md), the P1 entry on the discarded theme argument. It carries a verified reproduction and names the test gap that let it survive.
- **Spec section** — [feature-specification.md#user-interactions](feature-specification.md#user-interactions).

**Tests.**
- Unit: a channel constructed with a theme reports that theme from its own formatting-context factory. No such test exists today, which is why the defect survived.

**Acceptance criteria.**
- [ ] A theme passed to a channel takes effect.
- [ ] The regression test is written against the channel-level factory and survives W-20.

**Depends on.** `W-11`.

## W-13 — Suspension scoped to the destination

**Summary.** The suspension counter and the pending-output queue move onto the default destination, so pausing output for a prompt on the terminal no longer stalls a log file, and progress is cleared only on the destination being written to. A suspender constructed without naming a destination scopes to the default channel's destination. See plan: D-7, D-11.

**Description.**
1. Move the counter and the pending queue onto the destination.
2. Scope a destination-less suspender to the default channel's destination.
3. Replay pending output to the destination it was queued for.
4. Keep the single process-wide lock.

**Note on the gap this does not close.** The pause covers output going through yuio's own coordinated path. Direct writes to an unwrapped stream stay outside it, which is pre-existing and unchanged.

**References.**
- **Mechanics** — [artifacts/feature-technical-notes.md#t2-suspension-and-progress-clearing-are-scoped-to-a-destination](artifacts/feature-technical-notes.md#t2-suspension-and-progress-clearing-are-scoped-to-a-destination).
- **Spec section** — [feature-specification.md#coordinations](feature-specification.md#coordinations); [feature-specification.md#edge-cases-and-failure-modes](feature-specification.md#edge-cases-and-failure-modes).

**Tests.**
- Unit: suspending a file channel does not pause terminal output, and the reverse.
- Unit: a destination-less suspender pauses the default channel's destination and nothing else.
- Unit: pending output replays to the destination it was queued for.

**Acceptance criteria.**
- [ ] Suspension is per destination; one does not stall another.
- [ ] A destination-less suspender scopes to the default channel's destination.
- [ ] One process-wide lock retained.

**Depends on.** `W-6`, `W-8`.

## W-14 — Progress rendering follows the default channel

**Summary.** The task tree, the render context, the background thread, the signal handler, and the exit hook sit on the default destination, of which exactly one exists. Progress draws on the default channel's destination; if that stream is redirected, progress stops, with no opt-out. This is a user-visible behaviour change and must reach the changelog. See plan: D-6.

**Description.**
1. Move the render context, the task tree, the thread, the handler, and the exit hook onto the default destination.
2. Gate animated progress on that destination.
3. Do not add an opt-out. No caller has asked for one.

**Note on the reasoning, which should not be re-derived later.** When the process's streams are redirected it cannot assume it owns the terminal — other processes may be running against it in parallel. Drawing progress onto a terminal something else may be using is worse than losing the display. Secret prompts remain the deliberate exception, because they are rare and reaching a possibly-shared terminal beats silently reading a credential from somewhere unintended.

**References.**
- **Mechanics** — [artifacts/feature-technical-notes.md#t2-suspension-and-progress-clearing-are-scoped-to-a-destination](artifacts/feature-technical-notes.md#t2-suspension-and-progress-clearing-are-scoped-to-a-destination).
- **Spec section** — [feature-specification.md#coordinations](feature-specification.md#coordinations), the progress row.

**Tests.**
- Unit: progress stops when the default channel's stream is redirected, and continues when it is not.
- Unit: a secret prompt still reaches the terminal in the same run, guarding against this change rerouting it.

**Acceptance criteria.**
- [ ] Exactly one destination carries the thread, handler, task tree, and render context.
- [ ] Redirecting the default channel's stream stops progress, with no opt-out.
- [ ] The behaviour change is queued for the changelog.

**Depends on.** `W-13`.

## W-15 — Colour flag pre-parse scan boundaries

**Summary.** The command-line scan that resolves colour before argument parsing stops at the end-of-options separator, recognises a value joined to the flag and the bare flags but not a value in the following token, and treats an unrecognised value as absent so the declared flag reports it. Colour resolves once and does not change for the life of the program. Independent of the destination work and can land in parallel. See spec: D7.

**Description.**
1. Stop the scan at the end-of-options separator and ignore everything after it.
2. Recognise a joined value and the bare flags. Do **not** consume the following token.
3. Treat an unrecognised value as absent rather than guessing.

**Note on why a separated value is not accepted.** The package documents the opposite rule for boolean flags — a value may be given inline but not as a separate argument — and uses this very flag as its worked example of the hazard. A scan that consumes the next token turns a following subcommand name into a colour value.

**References.**
- **Spec section** — [feature-specification.md#edge-cases-and-failure-modes](feature-specification.md#edge-cases-and-failure-modes), the two colour-on-the-command-line rows; [feature-specification.md#coordinations](feature-specification.md#coordinations), the argument-parsing row.

**Tests.**
- Unit, table-driven over a synthetic argument vector: separator followed by a colour-looking token; joined value; separated value not consumed; unrecognised value; environment and command line together, command line winning.

**Acceptance criteria.**
- [ ] The scan stops at the separator.
- [ ] A following token is never consumed as a value.
- [ ] An unrecognised value is treated as absent and reported by the declared flag.

**Depends on.** `W-1`.

## W-16 — Channel constructor: one destination argument, real named parameters

**Summary.** A channel takes its destination once, at construction, as a **single** argument accepting either a stream or a full terminal — a terminal being the richer form of the same thing, so nothing is checked against anything. The standard-stream shortcuts go. The constructor is retyped with real named parameters at runtime, not only under type checking, so a removed argument raises rather than being silently swallowed. A channel reports its own resolved destination. See plan: D-24.

**Description.**
1. Collapse the destination arguments to one, accepting a stream or a terminal. Remove the mutual-exclusion check with them; there is nothing left to exclude.
2. Retype the constructor with real named parameters. Today the runtime constructor absorbs arbitrary keywords into a dictionary while the true signature is declared for type checkers only, so removing an argument would leave it accepted and ignored.
3. Expose the resolved destination, so a caller never recovers it by building a formatting context and reading it back — which is what the cookbook does today.

**Note on why silence is the worst outcome.** The justification for shipping without a compatibility layer is that callers are told clearly and once. A removed argument that is silently absorbed withholds exactly that: no error, no warning, no effect, and output quietly going somewhere else. A library cannot assume its callers run a type checker.

**References.**
- **Spec section** — [feature-specification.md#user-interactions](feature-specification.md#user-interactions), the affordances and the surface-change table.

**Tests.**
- Unit: passing a removed constructor argument raises.
- Unit: a channel built over a stream and one built over a terminal both report the resolved destination they actually write through.

**Acceptance criteria.**
- [ ] One destination argument; no exclusivity check anywhere.
- [ ] A removed argument raises at the call rather than being absorbed.
- [ ] A channel reports its own destination.

**Depends on.** `W-6`, `W-11`.

## W-17 — Message calls carry content, presentation flags, and a context — nothing else

**Summary.** Destination arguments and the five scalar formatting overrides come off every message function and every channel message method. A formatting context survives in its formatting role only and no longer names a destination. Width and theme are named on the channel or passed in a context. See spec: D4.

**Description.**
1. Remove the destination arguments and the five scalar formatting overrides from the message surface. Evidence for the second half: no call site anywhere in the package, its tests, its examples, or its documentation passes any of the five, while the explicit-context path has dozens of internal uses.
2. Shrink the channel-defaults resolution closure and its fixed whitelist accordingly.
3. Keep a channel that diverts emission working — the log-task pane is the in-repo case. It resolves its destination for capabilities and formatting while emitting into the pane.

**References.**
- **Spec section** — [feature-specification.md#user-interactions](feature-specification.md#user-interactions); [feature-specification.md#how-a-message-reaches-its-destination](feature-specification.md#how-a-message-reaches-its-destination), step 6 on diverted emission.

**Tests.**
- Unit: passing a removed message keyword raises rather than being silently accepted.
- Unit: the log-task pane still formats against its own destination while emitting into the pane.
- Existing message-formatting tests repointed at channel-level settings stay green.

**Acceptance criteria.**
- [ ] No message call accepts a destination in any form.
- [ ] The five scalar formatting overrides are gone from the message surface and available on the channel.
- [ ] Both duplicated exclusivity checks are deleted.

**Depends on.** `W-16`.

## W-18 — Lazy module attributes with typo detection preserved

**Summary.** The standard-stream channels exist as module attributes built on first access, nothing constructed at import, and the standard-error channel *is* the default channel behind the module-level message functions. The mechanism that makes an attribute lazy would, by default, tell type checkers that any attribute name on the module is valid — which for a library disables typo detection in downstream code, not just here. The shape that avoids it declares the names in a type-checking-only block and defines the hook in the runtime branch. See plan: D-5, D-8.

**Description.**
1. Add the two module attributes, built on first access and cached.
2. Declare the names for type checkers and define the hook only at runtime, so unknown-attribute detection survives.
3. Verify against all three checkers the project runs, not one. Each must report an error for a misspelled module attribute and resolve the declared names to their real type.

**Note on the precedent already in the tree.** The channel type already uses this declare-for-checkers, define-at-runtime split for its own constructor and passes all three checkers today, so the shape is not novel here.

**References.**
- **Mechanics** — [artifacts/feature-technical-notes.md#t3-lazy-module-attributes-must-stay-visible-to-type-checkers](artifacts/feature-technical-notes.md#t3-lazy-module-attributes-must-stay-visible-to-type-checkers).
- **Spec section** — [feature-specification.md#user-interactions](feature-specification.md#user-interactions).

**Tests.**
- Type: a deliberately misspelled module attribute run through the existing three-checker fixture, with exact expected diagnostics per checker.
- Type: positive type assertions on both attributes.
- Unit: neither channel is constructed at import; repeated access returns the same object.

**Acceptance criteria.**
- [ ] Both attributes build on first access, nothing at import.
- [ ] A misspelled module attribute is an error under pyright strict, ty, and pyrefly.
- [ ] The standard-error channel is the default channel, one object.

**Depends on.** `W-16`.

## W-19 — Global setup drops its terminal argument

**Summary.** Global setup configures theme and stream wrapping and customises the default channel, and no longer accepts a terminal. A caller who wants messages somewhere specific constructs a channel for it — the same amount of typing, without moving everyone else's output. Setup also does not set colour, which was resolved earlier and cannot change afterwards. See spec: D2, D23, D30.

**Description.**
1. Remove the terminal argument. It is the single global terminal this feature decomposes, so keeping it would preserve in one parameter the concept everything else removes.
2. Keep setup as the point where the built-in streams are captured, grouped, wired, and then wrapped.
3. Update the three in-repo call sites that pass a terminal, one of which is the fixture that runs every documentation example.

**References.**
- **Spec section** — [feature-specification.md#user-interactions](feature-specification.md#user-interactions), the affordances and the surface-change table; [feature-specification.md#deferred-yagni](feature-specification.md#deferred-yagni), on why pointing setup at a terminal was declined.

**Tests.**
- Unit: passing a terminal to setup raises.
- Unit: passing a colour argument to setup raises.
- Unit: setup still establishes the process-wide theme and performs stream wrapping when asked.

**Acceptance criteria.**
- [ ] Setup accepts no terminal and no colour.
- [ ] The three in-repo call sites are updated, including the documentation-example fixture.
- [ ] Setup still captures, groups, binds, and wraps.

**Depends on.** `W-16`.

## W-20 — Module-level context factory removed, private helper retained

**Summary.** There is no module-level way to build a formatting context; a context comes from a channel, which is what knows the destination it must be sized and coloured for. The public name leaves the export list and the documentation. **The body survives as a private helper** so string conversion keeps working until W-28 lands. See plan: D-20, spec: D25.

**Description.**
1. Remove the public module-level factory from the export list and the documentation.
2. Keep the body as a private helper. W-28 deletes it.
3. Sweep the six real call sites — five in the output layer, one in the formatting layer, none in the test suite.

**Note on a same-named method that must not be touched.** A method of the same name exists on the render context. It is a different API in a different layer with seven uses. A repository-wide grep for the name will return all of them; changing them breaks the widget layer.

**Note on why the export test will not catch this.** The export-consistency test walks the module for public names missing from the export list, so it catches additions and never notices a removal. The grep sweep is the check, not the test suite.

**References.**
- **Spec section** — [feature-specification.md#user-interactions](feature-specification.md#user-interactions), the surface-change table.

**Tests.**
- Unit: the removed name is no longer importable from the module.
- Grep sweep over the package, tests, documentation source, and examples returns clean for the removed name while leaving the render-context method's seven uses intact.

**Acceptance criteria.**
- [ ] The public factory is gone from the export list and the documentation.
- [ ] The private helper remains and string conversion still works.
- [ ] The render-context method is untouched.

**Depends on.** `W-12`, `W-17`.

## W-21 — Prompts follow their channel, with a terminal argument to force one

**Summary.** A question uses the default channel's destination and reads from that destination's input stream, unless a terminal is named on the call. Today every question routes unconditionally to the terminal and cannot be pointed anywhere. A record of the question and the chosen answer is written to the destination the prompt appeared on, so prompt and record stop landing in different places. See spec: D9, D11.

**Description.**
1. Route a question to the default channel's destination and read from that destination's input stream.
2. Add the terminal argument as the escape hatch. This introduces an argument rather than renaming one: today a question accepts no destination at all.
3. Write the question-and-answer record to the destination the prompt appeared on.
4. A message sent to a terminal that cannot be reached falls back to the default channel's destination rather than being lost.

**Note on the deliberate consequence.** Because a question follows its channel, redirecting that channel's destination sends the prompt there too — a program whose error stream is silenced can ask a question the user cannot see. This was raised by three reviewers and kept: the caller controls it by naming a terminal, and one rule with an explicit escape hatch was preferred to a fallback chain that would also separate prompt from record.

**References.**
- **Spec section** — [feature-specification.md#how-a-question-is-answered](feature-specification.md#how-a-question-is-answered); [feature-specification.md#forcing-a-question-to-reach-a-person](feature-specification.md#forcing-a-question-to-reach-a-person); [feature-specification.md#edge-cases-and-failure-modes](feature-specification.md#edge-cases-and-failure-modes).

**Tests.**
- Unit, on the three-legs fixture: the prompt and its record land on the default channel's destination.
- Unit: naming a terminal moves both to the terminal.
- Unit: a redirected destination with a terminal input stream still asks, prompt in the redirected destination, answer read from the terminal.
- Unit: a message to an unreachable terminal falls back rather than being lost.

**Acceptance criteria.**
- [ ] A question follows its channel unless a terminal is named.
- [ ] Prompt and record land on the same destination.
- [ ] The terminal argument works as the escape hatch.

**Depends on.** `W-14`, `W-18`.

## W-22 — Redirected input opt-in and end-of-input handling

**Summary.** One boolean lets a caller opt in to reading a non-terminal input stream. Without it, a non-terminal input stream means the question is not asked and the stream is left unread. End-of-input takes the unattended default or fails, and is never re-routed to the terminal even when one is attached. This is what makes an unattended run complete instead of hanging. See spec: D10, D13.

**Description.**
1. Add the opt-in boolean, defaulting to false.
2. With it set: write the prompt to the destination as usual, read one line, validate. Offer no rich selection prompt — a redirected stream cannot supply keystrokes. On a validation failure repeat, consuming further lines.
3. Without it: do not ask, do not read. Use the unattended default, falling back to the interactive default, and fail when neither exists.
4. End-of-input at the first read or mid-retry behaves the same as end-of-input generally.

**Note on the naming.** The flag names what the caller is permitting rather than which stream property is tested, and avoids a negation inside a true value. The word chosen is the one the library already uses for this condition in its own documentation.

**References.**
- **Spec section** — [feature-specification.md#accepting-a-redirected-input-source](feature-specification.md#accepting-a-redirected-input-source); [feature-specification.md#edge-cases-and-failure-modes](feature-specification.md#edge-cases-and-failure-modes); [feature-specification.md#user-interactions](feature-specification.md#user-interactions), the unattended contract.

**Tests.**
- Unit: opted-in read of one line from a buffer.
- Unit: retry consuming a second line after a validation failure.
- Unit: exhaustion at the first read and mid-retry both take the unattended default.
- Unit: without the opt-in, the input stream is at position zero after the call.

**Acceptance criteria.**
- [ ] Without the opt-in, a non-terminal input stream is never read.
- [ ] With it, a line is read and validated, with no rich prompt offered.
- [ ] End-of-input never re-routes to the terminal.

**Depends on.** `W-21`.

## W-23 — Skipped-question report, including the secret rule

**Summary.** Whenever a question is skipped, one line at default verbosity reports it — naming the question, the value used, and why it was not asked — on the destination the question would have used. For a question whose answer is secret, the report states only that a default was applied and never names the value. See plan: D-18, spec: D19, D28.

**Description.**
1. Emit the report on every skip path, including the no-terminal path.
2. Fix all four properties: one line, default verbosity, question plus value plus reason, on the destination the question would have used.
3. For a secret question, state that a default was applied and never name it.

**Note on why the secret case is the common one.** A detected continuous-integration run skips secret prompts by construction, which makes the skipped-secret path the normal one in exactly the environment most likely to be capturing output into a log. A default can itself be a credential read from the environment, so treating it as non-secret because the caller wrote it was rejected.

**References.**
- **Spec section** — [feature-specification.md#how-a-question-is-answered](feature-specification.md#how-a-question-is-answered), step 3; [feature-specification.md#user-interactions](feature-specification.md#user-interactions), the feedback block.

**Tests.**
- Unit: the report lands on the destination the question would have used, not the terminal.
- Unit: its text names question, value, and reason.
- Unit: a skipped secret question's report contains the reason but not the value, asserted by searching the emitted text for the value.
- Unit: the report appears at default verbosity.

**Acceptance criteria.**
- [ ] Every skip path reports, including the no-terminal path.
- [ ] A secret skip never names its value.

**Depends on.** `W-21`.

## W-24 — Prompt-style ladder and plain-prompt choice listing

**Summary.** A rich selection prompt when the destination is also a terminal and colour is available; otherwise a plain line prompt, which lists the valid choices in its own text. See spec: D14, D20.

**Description.**
1. Select the style from the destination's capability flags, which the harness already supplies.
2. Have the plain prompt list the valid choices, so a caller on it is not typing from memory.

**Note on why colour gates a rich prompt.** Colour availability stands in for support of the control sequences a rich prompt needs, not for colour as a preference. It is preserved current behaviour rather than a new choice. Listing the choices is what stops a user who disabled colour from losing the information as well as the widget.

**References.**
- **Spec section** — [feature-specification.md#how-a-question-is-answered](feature-specification.md#how-a-question-is-answered), step 4; [feature-specification.md#running-with-no-terminal-anywhere](feature-specification.md#running-with-no-terminal-anywhere).

**Tests.**
- Unit: terminal plus colour gives the rich prompt.
- Unit: terminal without colour gives the plain prompt.
- Unit: a non-terminal destination gives the plain prompt.
- Unit: the plain prompt's rendered text contains every valid choice.

**Acceptance criteria.**
- [ ] Each rung of the ladder is selected by capability flags.
- [ ] The plain prompt lists its choices.

**Depends on.** `W-21`.

## W-25 — Secret prompts: terminal by default, warned fallback, no CI exemption

**Summary.** Asking for a secret selects the terminal by default, so a redirected default channel cannot route a password prompt into a log file — the deliberate exception to prompts following their channel. When the terminal cannot be reached for **both** reading and writing, the prompt warns that the answer may be visible and then reads from the ordinary destination without suppressing echo. Detected continuous integration suppresses secret prompts with no exemption. See spec: D12, D15.

**Description.**
1. Default a secret question to the terminal.
2. On an unreachable terminal, warn **before** reading, then read from the ordinary destination with echo on.
3. A terminal writable but not readable, or the reverse, does not satisfy the input requirement.
4. Under detected continuous integration, do not ask, even with a terminal physically reachable.

**Note on the ordering of the warning.** The warning is the entire control. A test asserting only that it exists would pass a broken ordering, so assert it is emitted before the read. The warned fallback mirrors the standard library's password helper, which degrades rather than failing; a reviewer argued for failing by default and that was declined.

**References.**
- **Spec section** — [feature-specification.md#forcing-a-question-to-reach-a-person](feature-specification.md#forcing-a-question-to-reach-a-person); [feature-specification.md#edge-cases-and-failure-modes](feature-specification.md#edge-cases-and-failure-modes); [feature-specification.md#running-with-no-terminal-anywhere](feature-specification.md#running-with-no-terminal-anywhere).

**Tests.**
- Unit: the warning is emitted before the read, asserted on ordering.
- Unit: writable-not-readable and readable-not-writable both take the documented path.
- Unit: a detected-CI run with a reachable terminal still skips, and reports the skip without naming the value.

**Acceptance criteria.**
- [ ] Secret prompts default to the terminal.
- [ ] The warning precedes the read on the fallback path.
- [ ] Detected CI suppresses secret prompts with no exemption.

**Depends on.** `W-14`, `W-21`.

## W-26 — Resume notice targets the terminal

**Summary.** When a question is about to be asked and the program is not in the foreground of its terminal, the notice reporting that input is needed and how to resume goes to the terminal whenever one is reachable — regardless of which destination the question itself uses. A notice about a terminal is useless anywhere else. See spec: D22.

**Description.**
1. Route the notice to the terminal, not through the question's own formatting context as it is today.
2. A reachable terminal is already a precondition of the flow firing, since the foreground check needs a terminal descriptor to mean anything.

**References.**
- **Spec section** — [feature-specification.md#program-moved-to-the-background](feature-specification.md#program-moved-to-the-background); [feature-specification.md#user-interactions](feature-specification.md#user-interactions), the feedback block.

**Tests.**
- Unit: with foreground detection stubbed false and the question routed to a non-terminal destination, the notice appears on the terminal leg and is absent from the question's destination.

**Acceptance criteria.**
- [ ] The resume notice reaches the terminal regardless of the question's destination.

**Depends on.** `W-21`.

## W-27 — Child processes receive the terminal on all three streams

**Summary.** The editor and shell launches pin all three of the child's streams to the terminal. Today both pin input and output and leave error output inherited, so an editor's own failure messages land in the parent's redirected destination rather than where the user is looking. An unusable terminal stream produces an error naming the condition rather than a low-level stream failure. See plan: D-21, spec: D16.

**Description.**
1. Pin the child's error output to the terminal alongside its input and output.
2. Raise a named error when a terminal stream is unusable, rather than letting a descriptor lookup fail deep in the launch.
3. Keep suspension covering the destination the child inherits and not unrelated ones.

**Note on the evidence, which is reasoning rather than a report.** No incident or user report supports pinning the third stream. The argument is that pinning two of three so a full-screen editor works, while letting its errors land in a redirected destination, defeats the reason the other two were pinned. It is a judgment call and recorded as one. It is also a visibility change — a child's error output now reaches the terminal even when the parent's output was redirected for capture — so it belongs in the changelog.

**References.**
- **Spec section** — [feature-specification.md#coordinations](feature-specification.md#coordinations), the child-process and subprocess rows; [feature-specification.md#edge-cases-and-failure-modes](feature-specification.md#edge-cases-and-failure-modes), the unusable-streams row.
- **Mechanics** — [artifacts/feature-technical-notes.md#t2-suspension-and-progress-clearing-are-scoped-to-a-destination](artifacts/feature-technical-notes.md#t2-suspension-and-progress-clearing-are-scoped-to-a-destination).

**Tests.**
- Unit: the editor and shell tests assert the **launch arguments**, not buffer content. A real launch bypasses the mocked streams entirely, so asserting on output would test nothing.
- Unit: an unusable terminal stream raises the named error.

**Acceptance criteria.**
- [ ] All three of the child's streams point at the terminal.
- [ ] An unusable stream produces a named error.
- [ ] Tests assert launch arguments rather than output.

**Depends on.** `W-13`.

## W-28 — String conversion resolves through a registered factory slot

**Summary.** The formatting layer owns a slot the output layer fills when it is imported, and the formatting layer's upward function-scoped import into the output layer is removed. Converting a value to a string builds a fresh context from the factory when the output layer has been imported, and a self-contained context with no capabilities otherwise. Nothing is cached between conversions. **This item deletes the private helper W-20 left standing.** See spec: D26.

**Description.**
1. Add the slot to the formatting layer and register into it from the output layer at import time, not on first use — registering at import makes the behaviour deterministic.
2. Remove the upward import. It is the only thing keeping the package's imports acyclic at that boundary today.
3. Hold a *factory*, not a context. A formatting context is per-operation and not thread-safe, so caching one would be the defect this shape exists to avoid.
4. Delete the private helper from W-20.

**Note on what this does and does not close.** It removes the *string-conversion* route to constructing a manager, which is the most surprising one — a plain f-string reaching the output layer. It does **not** close the underlying hazard: the manager is still built lazily, still installs a signal handler when built, and a first touch from a worker thread by any other route still raises. W-2's fix is what closes that, and it must be present on this branch independently. Do not treat this item as superseding it.

**References.**
- **Spec section** — [feature-specification.md#coordinations](feature-specification.md#coordinations), the string-conversion row.
- **Defect list** — [../yuio-io-source-bugs.md](../yuio-io-source-bugs.md), the two P1 entries. This item removes one route to them; the fix itself is W-2's.

**Tests.**
- Integration, subprocess-isolated: a process importing only the formatting layer renders a value without capabilities, and its thread list and signal disposition are unchanged. Isolation is not optional — any earlier import of the output layer in the same session invalidates the premise.

**Acceptance criteria.**
- [ ] The upward import is gone and the slot is registered at import time.
- [ ] A fresh context per conversion; nothing cached.
- [ ] The private helper is deleted.
- [ ] A formatting-layer-only process starts no thread and installs no handler.

**Depends on.** `W-20`.

## W-29 — In-repo consumers, cookbook example, and documentation page

**Summary.** The command-line helper, the key-display script, the cookbook example, and its documentation page all move to the surviving surface. The example currently builds a channel with a removed shortcut and recovers its destination through a formatting-context round trip, which the new destination accessor replaces.

**Description.**
1. Update the standard-output message calls in the command-line helper and the key-display script.
2. Rewrite the cookbook example against the new constructor and the destination accessor.
3. Update its documentation page to match.
4. Invent no new documentation destination; the surface-change table is the migration guide and the changelog is where it is published.

**References.**
- **Spec section** — [feature-specification.md#user-interactions](feature-specification.md#user-interactions), the surface-change table, which doubles as the migration guide.

**Tests.**
- Integration: the documentation build succeeds.
- Integration: the documentation examples pass.
- Manual: the cookbook example runs.
- Grep sweep over the package, examples, and documentation source returns no stale references to removed names.

**Acceptance criteria.**
- [ ] Every in-repo consumer uses only the surviving surface.
- [ ] The documentation build and its examples pass.

**Depends on.** `W-17`, `W-18`, `W-19`, `W-20`.

## W-30 — Bundled agent references updated

**Summary.** The nine bundled agent-reference files documenting the output surface use only the surviving surface — no removed destination arguments, no removed scalar formatting overrides on message calls, no module-level context factory — with the new module attributes, the question terminal argument, and the redirected-input flag documented in their place.

**Description.**
1. Confirm the reference files are committed or stashed before editing. Several are modified in the working tree; this is a status check, not a design call.
2. Update all nine — the skill entry point and eight reference documents — for the surviving surface.
3. Match the documented call shapes to the retyped constructor and message signatures.

**Note on the count.** This surface was recorded as four files during planning and is nine. A migration sweep sized against four would leave five documents describing an API that no longer exists.

**References.**
- **Spec section** — [feature-specification.md#user-interactions](feature-specification.md#user-interactions), the surface-change table.

**Tests.**
- Grep sweep across the reference set for every removed name returns clean.
- The documented call shapes match the implemented signatures.

**Acceptance criteria.**
- [ ] All nine files use only the surviving surface.
- [ ] Working-tree state was checked before editing.

**Depends on.** `W-29`.

## W-31 — Changelog entry carrying the migration guide

**Summary.** One changelog entry under the already-open unreleased section, which already carries three breaking entries in this subsystem — so this break rides an existing major bump rather than causing one. It carries the surface-change table as the migration guide, the progress behaviour change and its reasoning, the child-error-output visibility change, and the four places this work diverges from the specification as originally written. See plan: D-14.

**Description.**
1. Write one entry under the unreleased section, following the repository's existing breaking-change convention.
2. Include the surface-change table as the migration guide.
3. State the progress behaviour change and why: redirecting the default channel's stream loses animated progress, with no opt-out, because a process whose streams are redirected cannot assume it owns the terminal.
4. State the child-error-output visibility change.
5. Note the four specification divergences, which were reconciled into the specification during planning.

**Note on why this is a work item and not a footnote.** The break ships without a compatibility layer, so this entry is the entire mitigation. A reader should be able to migrate from it without opening the specification.

**References.**
- **Spec section** — [feature-specification.md#user-interactions](feature-specification.md#user-interactions), the surface-change table; [feature-specification.md#outcome](feature-specification.md#outcome).

**Tests.**
- Manual: the entry reads as a migration guide on its own.
- `poe lint` passes the changelog's conventions.

**Acceptance criteria.**
- [ ] One entry under the unreleased section carrying the migration table.
- [ ] The progress and child-stream behaviour changes are both stated.
- [ ] A reader can migrate from the entry alone.

**Depends on.** `W-21`, `W-27`, `W-28`, `W-29`.

## W-32 — Comment-etiquette pass and full gate

**Summary.** A self-review pass over everything this work produced, against the repository's binding comment rules, followed by the full gate. See plan: D-19.

**Description.**
1. Move implementation detail into code comments rather than docstrings.
2. Shrink comments mercilessly. Cut anything obvious from the code, and anything a reader would meet with "why would I need to know this".
3. Ensure comments describe the current state only — never history, decisions, or what is absent.
4. Remove every transient identifier from code: specification decisions, technical notes, review findings, and work-item names. Only issue and pull-request identifiers are permitted.
5. Run the full gate.

**Note on why this is its own item.** These artifacts are dense with identifiers, and this is exactly the kind of change where someone reaches for a comment citing the decision that motivated a line. The repository's own rules prohibit that, and the same rules prescribe this pass.

**References.**
- **Coding standard** — [CLAUDE.md](../../../CLAUDE.md), the comment-etiquette section, which is binding and is the source of the self-review requirement.

**Tests.**
- `poe lint`.
- All three type checkers.
- `poe test-all` on every supported Python version, and `poe test-extra`.
- `poe ci`.
- A final grep for decision and note identifiers across the package and tests returns clean.

**Acceptance criteria.**
- [ ] No transient identifiers appear anywhere in code.
- [ ] Comments describe current state only, and implementation detail is in comments rather than docstrings.
- [ ] `poe ci` is green and all three checkers pass.

**Depends on.** `W-9`, `W-15`, `W-25`, `W-26`, `W-30`, `W-31`.

## W-33 — Backport the crash fix and release the patch

**Summary.** Cherry-pick the worker-thread crash fix onto a branch cut from the last released tag and release it as a patch. Deliberately scheduled last, so what gets cherry-picked is a change that has lived on `main` through the whole break and been exercised by the full suite, rather than one maintained on a parallel branch. See plan: D-12.

**Description.**
1. Cut a branch from the last released tag. **Never from `main`** — `main` carries three unreleased breaking changes in this subsystem plus everything this feature did, none of which belongs in a patch release.
2. Cherry-pick the crash fix from W-2 and nothing else. If the fix does not apply cleanly, adapt it rather than pulling in neighbouring commits; the primary target has churned considerably since the tag.
3. Confirm the defect is present at the tag before fixing, and absent after. Both routes to construction, not just the string-conversion one.
4. Release with its own changelog entry describing a fixed crash and nothing else, so a reader can take it without reading anything about the break.
5. Run the full suite on the backport branch. It does not inherit the break's test changes, so this is a distinct run, not a repeat of the gate in W-32.

**Note on the accepted cost of scheduling this last.** The crash stays live on the released line for the duration of the break work. That was chosen knowingly, in exchange for cherry-picking a fix that has been exercised rather than carrying a parallel branch across the whole effort. If the break slips substantially, this item can be pulled forward independently — nothing in it depends on the break's outcome, only on W-2 existing.

**Note on what this is not.** Not a second fix. The change is W-2's, moved to another line. If the two diverge, `main` is authoritative and this branch is wrong.

**References.**
- **Defect list** — [../yuio-io-source-bugs.md](../yuio-io-source-bugs.md), the two P1 entries, whose reproductions are the acceptance check at the tag.

**Tests.**
- Unit: both reproductions fail at the tag before the cherry-pick and pass after.
- `poe test-all` on the backport branch, across every supported Python version.

**Acceptance criteria.**
- [ ] The branch is cut from the last released tag and carries no unreleased breaking change.
- [ ] Only the crash fix is cherry-picked.
- [ ] Both reproductions are verified failing before and passing after.
- [ ] Released with a changelog entry naming only the crash fix.

**Depends on.** `W-2`, `W-32`.
