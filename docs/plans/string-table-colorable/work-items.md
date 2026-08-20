# Work Items — Table rendering for lazily-formatted strings

Broken down from [feature-implementation-plan.md](feature-implementation-plan.md). Work items are numbered `W-N` for cross-reference only. `Depends on` lines refer to other work items in this file.

All 27 items are **AFK** — implementable and mergeable without a synchronous decision. The plan closed all seven of its open items before this breakdown, so nothing here waits on a design call.

**W-1 through W-23 ship together** as the smallest user-visible slice. Nothing renders to the specification's default appearance until W-20, because that default is a full grid — a table without junctions would ship a default the specification forbids. W-1 through W-14 are therefore *verifiable* rather than *demoable*, which is deliberate: the highest-risk logic, where the width invariant is won or lost, depends on nothing but integers and can be property-tested before any appearance question settles. W-24 (alignment) and W-25 through W-27 (inferred and decimal alignment) are additive and ship after.

**Three fronts can run in parallel from a cold start:** W-1–W-4 (integers only), W-5–W-8 (junctions, of which only W-8 touches `yuio/theme.py`), and W-9–W-13 (data model and the clip primitive). They converge at W-15.

## Shared reference artifacts

- **Specification** — [feature-specification.md](feature-specification.md). The behavior each item realizes. Most-cited sections: [Terms](feature-specification.md#terms), [Outcome](feature-specification.md#outcome), [Primary flow](feature-specification.md#primary-flow), [Alternate flows and states](feature-specification.md#alternate-flows-and-states), [Edge cases and failure modes](feature-specification.md#edge-cases-and-failure-modes), [Coordinations](feature-specification.md#coordinations).
- **Committed mechanics** — [artifacts/feature-technical-notes.md](artifacts/feature-technical-notes.md). `T1` column width selection, `T2` junction derivation, `T3` single-word headings, `T4` width-sensitive content. These are binding, not advisory.
- **Comment etiquette** — [CLAUDE.md](../../../CLAUDE.md), "Comment etiquette". Implementation detail belongs in code comments and not docstrings; comments stay minimal and describe current state only. **No planning identifier — `D-N`, `T#`, `F#`, `W-N` — appears in any code comment.** They are transient.

## Standing criteria

These apply to every code item and are not repeated per item.

- `poe lint` passes, and the comment self-review pass in [CLAUDE.md](../../../CLAUDE.md) has been done over every file touched.
- No golden file is added under `test/regression_data/`. Table output is asserted inline, because the golden serialiser joins lines with newlines and so cannot distinguish zero lines from one empty line — which is exactly the empty-table case. See plan: D-11.
- Tests for `yuio/_table.py` internals follow the repository's per-module `test_*.py` convention.
- "Property test" in this repository means an exhaustive or parametrized sweep over enumerated domains. There is no `hypothesis` dependency in any group, and adding one is out of scope.

## W-1 — Chrome cost model

**Summary.** Deliver the chrome cost function in a new private `yuio/_table.py`: the number of cells consumed by everything that is not cell content, as a pure function of column count, padding, border presence and the column rulers actually drawn. The content budget is the available width minus that cost. Pure integer arithmetic — no string type, no theme, no render context. See plan: Work Unit 1, D13, D22.

**Description.**
1. Compute chrome as a function of `(column_count, padding, border_present, drawn_column_rulers)`. Padding is one table-wide value applied inside every cell on both sides, so its contribution is a single multiplication rather than a per-column sum.
2. A suppressed column ruler costs nothing and returns its width to the content budget — only rulers actually drawn are counted.
3. Expose the content budget as `available_width − chrome`. A stated column width measures content cells only, so it means the same thing at every padding and border setting.
4. Clamp padding at zero. There is no upper bound; a large value is handled by the ladder in W-2 rather than rejected.

**References.**
- **Spec section** — [feature-specification.md#terms](feature-specification.md#terms) for the definition of *chrome*; [feature-specification.md#primary-flow](feature-specification.md#primary-flow) step 4; [feature-specification.md#alternate-flows-and-states](feature-specification.md#alternate-flows-and-states), "Columns grouped visually".
- **Committed mechanic** — [artifacts/feature-technical-notes.md](artifacts/feature-technical-notes.md), `T1`, first paragraph.

**Tests.**
- Unit sweep over (column count × padding × border on/off × per-column ruler suppression): computed chrome equals an independently written closed-form expression.
- Unit: suppressing one column ruler reduces chrome by exactly one cell.
- Unit: padding contributes exactly `2 × padding × columns`.
- Unit: negative padding clamps to zero and does not raise.

**Acceptance criteria.**
- [ ] Chrome is a pure function of integers — the module imports no theme, render context or string type at this layer.
- [ ] Suppressed rulers are excluded from the cost.
- [ ] The closed-form cross-check passes across the full sweep.
- [ ] Padding clamps at zero; no input raises.

**Depends on.** `None.`

## W-2 — Chrome degradation ladder

**Summary.** Deliver the shed ladder that fires when chrome alone exceeds the available width: **column rulers, then the border, then padding** — in that order — and only then is content clipped. Row rulers are never shed, because a horizontal line consumes no width and shedding it would recover nothing. See plan: Work Unit 1, D36, D23, D-27.

**Description.**
1. When chrome exceeds the width, shed in the fixed order above, re-testing after each rung.
2. Never shed row rulers. This is the point of the decision: an earlier ordering put them first, where the rung recovered zero cells against a width shortfall.
3. Every stage leaves the table rectangular and within its width.
4. Nothing raises at any width, including width 1.

**Note on scope boundary with W-1.** W-1 owns the arithmetic identity — what chrome costs. This item owns the ordered state machine — what gets dropped and in what order. They are split because the verifications are different in kind: one is a closed-form cross-check, the other is an ordering property with a no-zero-recovery assertion.

**References.**
- **Spec section** — [feature-specification.md#edge-cases-and-failure-modes](feature-specification.md#edge-cases-and-failure-modes), first row.
- **Committed mechanic** — [artifacts/feature-technical-notes.md](artifacts/feature-technical-notes.md), `T1`.

**Tests.**
- Property sweep from a comfortable width down to 1: surviving chrome never exceeds the width.
- Property: rungs fire in order and never out of it.
- Property: **no rung recovers zero width.** This pins the defect the current ordering exists to prevent.
- Unit: a large padding value reaches the ladder rather than raising.

**Acceptance criteria.**
- [ ] The ladder is the three-rung order above; row rulers are never shed.
- [ ] Every rung recovers at least one cell when it fires.
- [ ] The table stays rectangular and within its width at every stage down to width 1.
- [ ] No input raises.

**Depends on.** `W-1.`

## W-3 — Column normalisation and the budget-sharing loop

**Summary.** Reduce every column to an integer `(min, max, stated, no_wrap)` tuple and deliver the sharing loop: distribute the budget among competing columns, clamp each against its own narrowest and widest form, **freeze on violation inside the loop** and return the frozen column's unused share, then repeat. Whole cells only, remainder to the leftmost competing columns. See plan: Work Unit 2, D-7, D31, D33.

**Description.**
1. Normalise each column to an integer tuple. A stated width yields `(w, w)`; a no-wrap column yields its natural width twice; otherwise the measured pair clamped by any stated minimum and maximum.
2. Where a stated minimum exceeds a stated maximum, the minimum wins.
3. Stated-width and no-wrap columns take their size and do not compete for the budget.
4. Run the sharing loop until it settles. Enforce limits **inside** the loop by freezing on violation — never apply them once before it begins.
5. Terminate on the two stated conditions **plus a post-condition** on the total. The all-columns-stated case satisfies both stated conditions vacuously while the total may still exceed the budget, so the post-condition is what actually stops it.
6. Allocate whole cells; give the division remainder to the leftmost competing columns so repeat renders are identical.

**References.**
- **Spec section** — [feature-specification.md#primary-flow](feature-specification.md#primary-flow) step 5; [feature-specification.md#edge-cases-and-failure-modes](feature-specification.md#edge-cases-and-failure-modes), the four stated-width rows.
- **Committed mechanic** — [artifacts/feature-technical-notes.md](artifacts/feature-technical-notes.md), `T1`, the three load-bearing properties — in particular "Limits are enforced inside the loop" and "Termination tests both conditions".

**Tests.**
- Property over integer inputs only: allocated total plus chrome never exceeds the available width.
- Property: no column is allocated below one cell.
- Unit: **the all-columns-stated vacuous-exit case** — both stated termination conditions hold while the total exceeds the budget, and the post-condition catches it.
- Unit: the remainder lands on the leftmost competing columns.
- Unit: repeat runs on identical input produce identical output.
- Unit: applying limits once before the loop instead of freezing inside it produces a different, wrong allocation on at least one input.

**Acceptance criteria.**
- [ ] The allocator takes integers and returns integers; it imports no string type, theme or render context.
- [ ] Limits are enforced by freezing inside the loop.
- [ ] Termination tests both stated conditions and the post-condition.
- [ ] Allocation is deterministic across repeat runs.

**Depends on.** `W-2.`

## W-4 — Below-narrowest uniform squeeze and the one-cell floor

**Summary.** Deliver the path taken when the sum of narrowest forms exceeds the budget: every competing column is reduced toward one cell by the **same uniform share**, never one column starving the rest, and no column ever falls below one cell. Reducing below the narrowest form hands the overflow to clipping and never breaks a word across lines. See plan: Work Unit 2, D28.

**Description.**
1. Detect the case where the narrowest forms do not collectively fit.
2. Reduce every competing column toward one cell by a uniform share, so a table of long file paths elides all of them rather than one column consuming the budget.
3. Floor every column at one cell. This is what stops an all-empty column from measuring zero and pushing the table over its width.
4. Hand anything still over-wide to the clip primitive (W-13); never break a word mid-way at this layer.

**Note on scope boundary with W-3.** Split because "narrowest forms are not inviolable" is a distinct code path with its own property, and because the one-cell floor guards a different defect from the sharing loop's.

**References.**
- **Spec section** — [feature-specification.md#edge-cases-and-failure-modes](feature-specification.md#edge-cases-and-failure-modes), "Every cell in a column is empty" and "A column holds content with no interior break point".
- **Committed mechanic** — [artifacts/feature-technical-notes.md](artifacts/feature-technical-notes.md), `T1`, "Narrowest forms are not inviolable".

**Tests.**
- Property over budgets below the sum of narrowest forms: every competing column shrinks and none reaches zero.
- Property: the reduction share is uniform across columns, to within the deterministic remainder.
- Unit: a table of long paths elides all of them rather than starving the other columns.
- Unit: an all-empty column measures one cell, not zero.

**Acceptance criteria.**
- [ ] No column is ever allocated zero cells at any budget.
- [ ] Reduction is uniform across competing columns.
- [ ] No word is broken mid-way by this layer.

**Depends on.** `W-3.`

## W-5 — `TableWeight` ruler-weight enum

**Summary.** Deliver `TableWeight` in `yuio/string.py`: a string-valued enum with `NONE`, `LIGHT` and `STRONG`, following the `ListMarkerKind` precedent in `yuio/doc.py`. "Absent" is a member, so `None` keeps its package-wide meaning of inherit-from-theme and no sentinel is invented. See plan: Work Unit 3, D-21, D-4, D-29, D25.

**Description.**
1. Define the enum with values equal to their member names, one docstring per member.
2. Document that this scale is **not** `Hr`'s. `Hr` takes an `int | str` weight on a separate numbering, and the two are deliberately not reconciled; the docstrings explain the distinction while the type checkers enforce it.
3. An integer scale on `Hr`'s numbering was rejected because `0` and `None` are both falsy, which would make absent and inherit indistinguishable to any truthiness test.

**References.**
- **Spec section** — [feature-specification.md#terms](feature-specification.md#terms), *Weight*; [feature-specification.md#open-items](feature-specification.md#open-items), item 5.
- **Repo precedent** — `yuio/doc.py`, `ListMarkerKind`, for the enum shape.

**Tests.**
- Unit: members are string-valued and distinct.
- Unit: `TableWeight.NONE` is truthy, so it survives a truthiness test that `None` does not.
- Doctest: the docstring example naming both scales executes under sybil.

**Acceptance criteria.**
- [ ] The enum follows the existing string-valued precedent.
- [ ] `NONE` and `None` are distinguishable by truthiness.
- [ ] Both this docstring and `Hr`'s note that the other scale exists and differs.

**Depends on.** `None.`

## W-6 — Four-edge to junction encoder

**Summary.** Deliver a pure function in `yuio/_table.py` mapping the four edges meeting at a junction — north, east, south, west, each absent, light or strong — to a junction flag value, plus the strong-family selection bit. Because the four edges come from the row and column descriptions on either side, per-row and per-column rulers need no additional machinery. See plan: Work Unit 3, D6, D8.

**Description.**
1. Encode a four-edge weight tuple into the flag value the existing junction type represents, matching its documented two-bits-per-direction layout.
2. Derive each junction's edges from the descriptions adjacent to it, so no caller or theme author ever writes a character.
3. Keep this function free of theme lookups — it maps weights to a flag, and W-8 maps a flag to a character.

**References.**
- **Spec section** — [feature-specification.md#primary-flow](feature-specification.md#primary-flow) step 9.
- **Committed mechanic** — [artifacts/feature-technical-notes.md](artifacts/feature-technical-notes.md), `T2`.
- **Repo reference** — `yuio/theme.py`, the junction flag definitions and their `__repr__` decoding.

**Tests.**
- Unit: every four-edge weight combination maps to exactly one flag value, and the mapping is injective within a family.
- Unit: the bit layout matches the existing flag type's own decoding.
- Unit: the function performs no theme lookup, so it is verifiable before W-8 exists.

**Acceptance criteria.**
- [ ] Encoding is total over the weight space and injective within a family.
- [ ] No theme dependency at this layer.

**Depends on.** `W-5.`

## W-7 — Independent junction oracle

**Summary.** Deliver a test-only oracle that derives the expected junction character for a set of four edge weights from the Unicode character database, stdlib only, **stated independently of the lookup tables under test**. Consumed by W-8, W-20 and W-21. See plan: Work Unit 3, D-10.

**Description.**
1. Build a reverse index over the box-drawing block by parsing each character's Unicode name into a direction-to-weight signature.
2. Decode each junction flag key into a requested signature and compare.
3. Where the character database defines no exact character, record a substitution rather than asserting an exact match — the double-line family maps its combinations onto fewer characters and is off the shipping path for this version.
4. Import nothing from the theme module. That independence is the entire point.

**Note on why this exists.** Junction characters **cannot** be verified against the implementation's own lookup table: a stored sample and the implementation share one source, so a wrong entry would be recorded as expected output. A defect of exactly this kind shipped in this table and survived until it was found by inspection. This oracle is the only check that can support the claim that no combination produces an inconsistent corner.

**References.**
- **Committed mechanic** — [artifacts/feature-technical-notes.md](artifacts/feature-technical-notes.md), `T2`, final three paragraphs.

**Tests.**
- Unit: the oracle derives its characters from Unicode names alone and imports nothing from the theme module.
- Unit: **mutation check** — rebinding the historically-wrong entry back to its old value makes the comparison fail.
- Unit: double-family entries are recorded as substitutions, not exact-match failures.

**Acceptance criteria.**
- [ ] The oracle has no import path to the symbol tables it checks.
- [ ] The mutation check fails when the historical defect is reintroduced.
- [ ] Substitutions are classified, not silently passed or failed.

**Depends on.** `None.`

## W-8 — Private theme junction accessor

**Summary.** Deliver a private accessor in `yuio/theme.py` from a junction flag value to a single character, over the two existing symbol tables, with Unicode/ASCII selection and a **one-cell default on a miss** — not the empty string. No public theme addition. See plan: Work Unit 3, D-9, D-23, D7, D6.

**Description.**
1. Add a private accessor mirroring the *shape* of the existing decoration accessor but **not its miss behavior**, which returns the empty string.
2. Return exactly one cell for any key, including keys absent from the tables. Most of the representable flag space is absent, so inheriting an empty-string miss would silently break the width invariant.
3. Select the Unicode or ASCII table from the terminal's capability, as the existing decoration accessor does.
4. Keep it private. A public accessor would re-open a decision the maintainer deliberately took once, when a public accessor system was added and then removed.

**Note on concurrency.** **This is the only item that touches `yuio/theme.py`, which the maintainer is actively editing.** It is independent of W-1–W-4 and W-9–W-14 and can be worked in parallel with any of them. Keep the diff confined to the accessor to minimise rebase friction.

**References.**
- **Spec section** — [feature-specification.md#coordinations](feature-specification.md#coordinations), "With the theme".
- **Committed mechanic** — [artifacts/feature-technical-notes.md](artifacts/feature-technical-notes.md), `T2`, closing paragraph — plain substitutes are one cell wide, so substituting changes neither line count nor any line's width.
- **Repo reference** — `yuio/theme.py`, the existing decoration accessor, for the shape to mirror and the miss behavior to avoid.

**Tests.**
- Unit: **totality** — every representable flag combination returns exactly one cell, in both Unicode and ASCII mode.
- Unit: fidelity against the W-7 oracle across the light-plus-strong family.
- Unit: the W-7 mutation check runs here end to end.

**Acceptance criteria.**
- [ ] No key returns a zero-width or multi-cell result.
- [ ] Nothing public is added to the theme module.
- [ ] Fidelity is asserted against the independent oracle, never against the tables themselves.

**Depends on.** `W-6, W-7.`

## W-9 — `Row` and `Column` description objects

**Summary.** Deliver `Row(*, color=None, ruler=None)` and `Column(*, color=None, ruler=None, width=None, min_width=None, max_width=None, no_wrap=False)` in `yuio/string.py`. Final, immutable, every field defaulting, so `Row()` and `Column()` are valid filler. Not yet exported. See plan: Work Unit 4, D-20, D-4, D2, D1.

**Description.**
1. Define both classes as final and immutable, with every field keyword-only and defaulted.
2. `Column` carries four width fields because the specification commits to behavior for each: a stated width the budget overrides, a stated minimum exceeding a stated maximum, every column stated, and a column withdrawn from sharing.
3. `color` accepts a resolved color or a color path. Accepting the path is what lets W-26 compare the color **as stored** rather than as resolved.
4. `ruler` accepts a `TableWeight` member or `None`, with distinct meanings — absent versus inherit-from-theme.
5. Contradictory width fields are accepted at construction and resolved during allocation, not rejected here.

**References.**
- **Spec section** — [feature-specification.md#primary-flow](feature-specification.md#primary-flow) step 2; [feature-specification.md#edge-cases-and-failure-modes](feature-specification.md#edge-cases-and-failure-modes), the stated-width rows.

**Tests.**
- Unit: construction with no arguments succeeds for both classes.
- Unit: instances are immutable and the classes are final.
- Unit: a `min_width` above `max_width` is accepted at construction and does not raise.
- Unit: `ruler=TableWeight.NONE` and `ruler=None` are distinguishable.

**Acceptance criteria.**
- [ ] `Row()` and `Column()` are valid and usable as filler.
- [ ] Both classes are immutable and final.
- [ ] No constructor input raises.

**Depends on.** `W-5.`

## W-10 — `Table` construction and grid capture

**Summary.** Deliver `Table(cells, /, *, headers=None, rows=None, columns=None, border=None, padding=None, width=None)` in `yuio/string.py`. The grid is **copied at construction**, ragged rows are padded, a bare string where a row is expected is a single-cell row, and description sequences are positional, `None`-sparse and may be short. No input path raises. See plan: Work Unit 4, D26, D16, D-3, D-5, D30.

**Description.**
1. Copy the grid at construction rather than storing the caller's sequence by reference, so later mutation by the caller changes nothing that renders. This is stronger than the nearest codebase precedent, and the extra strength is what stops a self-referential cell being reachable.
2. Pad ragged rows with empty cells; the table has as many columns as the longest row.
3. Treat a bare string supplied where a row is expected as a **single-cell row**. This case type-checks because a string is both printable content and a sequence of printable content, so no checker flags it and a meaning has to be chosen.
4. Accept description sequences that hold `None` for an undescribed row or column and that are shorter than their axis; ignore surplus entries.
5. Raise on nothing.

**References.**
- **Spec section** — [feature-specification.md#primary-flow](feature-specification.md#primary-flow) step 1; [feature-specification.md#edge-cases-and-failure-modes](feature-specification.md#edge-cases-and-failure-modes), the ragged-row and surplus-description rows.

**Tests.**
- Unit: mutating the caller's sequence after construction changes nothing that renders.
- Unit: ragged rows pad; column count equals the longest row.
- Unit: surplus row and column descriptions are ignored.
- Unit: a bare string is one cell.
- Unit: `None` holes and short description sequences are accepted.
- Unit: no constructor input raises, across the degenerate grid set.

**Acceptance criteria.**
- [ ] The grid is copied, not aliased.
- [ ] Ragged, sparse and short inputs all construct successfully.
- [ ] A bare string yields a one-cell row.

**Depends on.** `W-9.`

## W-11 — `headers=` sugar

**Summary.** Deliver the `headers=` argument: it prepends **one content row *and* one row description**, so caller-supplied row descriptions stay matched to the rows the caller wrote. The prepended description carries the heading color and a ruler. See plan: Work Unit 4, D3, D16.

**Description.**
1. Prepend both the content row and its description together, in one place, so nothing downstream needs to know headings existed and no index shifts.
2. The prepended description carries the heading color path and a ruler weight.
3. Note the deliberate asymmetry: naming more columns than the content has **widens** the table, because names form a row; supplying more column *descriptions* than there are columns does not.

**Note on scope boundary with W-10.** Split because the index-shift correctness of the paired prepend is a separable verification from grid capture — and two reviewers independently expected an off-by-one here that does not exist, which is worth pinning by test.

**References.**
- **Spec section** — [feature-specification.md#alternate-flows-and-states](feature-specification.md#alternate-flows-and-states), "Column names given" and "Several heading rows, or a heading column".

**Tests.**
- Unit: with `headers=` and caller-supplied row descriptions, description *k* still describes the caller's row *k*.
- Unit: naming more columns than the content widens the table.
- Unit: supplying more column descriptions than columns does not widen it.
- Unit: an empty grid with named columns is non-empty.

**Acceptance criteria.**
- [ ] Caller-supplied row descriptions are unshifted by the sugar.
- [ ] The widening asymmetry between names and descriptions is pinned by test.

**Depends on.** `W-10.`

## W-12 — Static-typing conformance corpus

**Summary.** Deliver a type-checking corpus asserting the type-system guard, using the existing multi-checker fixture in `test/conftest.py`. Without this, the decision that the guard against passing row data to `rows=` is the type system rather than a runtime check is unverified. See plan: Work Unit 4, D-2.

**Description.**
1. Use the existing fixture, which is already parametrized over the three configured checkers and has a usage precedent in the test suite.
2. Assert that row *data* passed to `rows=` is rejected by all three checkers, with exact expectations.
3. Assert that the documented-good shapes type-check clean, including a bare string where a row is expected.

**Note on why this is its own item.** The plan chose the type system over a runtime check deliberately — a runtime raise would sit uneasily beside the no-failure commitment. That choice is only sound if the rejection is actually verified, which makes this corpus load-bearing rather than incidental.

**References.**
- **Spec section** — [feature-specification.md#primary-flow](feature-specification.md#primary-flow) step 2.
- **Repo reference** — `test/conftest.py`, the multi-checker fixture and its expectation mapping; its existing usage in the io tests.

**Tests.**
- Type-check: row data passed to `rows=` is rejected by all three checkers.
- Type-check: a bare string supplied where a row is expected passes clean.
- Type-check: every documented argument shape for all three constructs passes clean.

**Acceptance criteria.**
- [ ] The wrong-argument case is rejected by all three checkers.
- [ ] No runtime type validation is added.

**Depends on.** `W-10, W-11.`

## W-13 — Table-owned clip-and-pad primitive

**Summary.** Deliver a clip-and-pad-to-exact-width primitive in `yuio/_table.py` that **measures the overflow marker** rather than assuming it is one cell, drops a double-width character whole and pads back rather than leaving the line short, and drops the marker entirely when the column is narrower than it. Ships with a test theme carrying a **multi-cell** marker. See plan: Work Unit 5, D-6, D28.

**Description.**
1. Clip to exactly the target width and pad back to exactly that width. Short is as wrong as long.
2. Measure the overflow marker's display width. The shared wrapper's ellipsis path increments the line width by exactly one cell regardless of the marker's real width, and every other construct in the library depends on that path — so the table owns this rather than the wrapper being changed.
3. Resolve the marker through the existing overflow decoration key; add no new theme key.
4. Where the column's content width is smaller than the marker, drop the marker and clip silently.
5. Add a test theme configured with a multi-cell marker, reused by W-21. Every shipped theme carries a one-cell marker, so no default-theme test can see this class of defect.

**Note on scope boundary.** This primitive consumes a rendered string, not a `Table`, so it is independent of the data model and can be built in parallel with W-1–W-12.

**References.**
- **Spec section** — [feature-specification.md#edge-cases-and-failure-modes](feature-specification.md#edge-cases-and-failure-modes), the clipping rows.
- **Committed mechanic** — [artifacts/feature-technical-notes.md](artifacts/feature-technical-notes.md), `T4`, closing paragraph — content that lays itself out is returned intact when it exceeds the width it was given.

**Tests.**
- Unit: a four-cell-wide double-width string clipped at 4 pads back to **exactly** 4.
- Unit: a multi-cell themed marker still yields exact width.
- Unit: a column narrower than the marker drops the marker and clips silently.
- Unit: a nineteen-cell no-wrap block asked to fit five comes back exactly five.
- Run the whole set under both the default theme and the multi-cell-marker theme.

**Acceptance criteria.**
- [ ] Output is exactly the target width for every input, never short and never long.
- [ ] The marker's display width is measured, not assumed.
- [ ] The suite runs under a multi-cell-marker theme.
- [ ] No change is made to the shared wrapper.

**Depends on.** `None.`

## W-14 — Cell measurement: natural forms and two bounded probes

**Summary.** Deliver per-column measurement: the widest form (longest line if nothing wrapped) and the narrowest form (smallest width at which wrapping **without breaking mid-word** produces no over-wide line), computed through the library's own wrapping. For content that lays itself out, measure at **two bounded widths** and **never at a sentinel**. See plan: Work Unit 5, D35, D27, D34.

**Description.**
1. Compute the narrowest form through the library's own wrapping with word-breaking disabled. Using the library's tokenizer rather than a parallel rule is what makes the identical-wrapping commitment true by construction — and it correctly finds interior break points a naive longest-word rule would miss, such as hyphens.
2. Measure width-sensitive content by rendering it at two bounded widths: the content budget and a narrow probe. **Never probe at a sentinel or unbounded width** — content that fills whatever it is given will materialise it, and a column measured that way has an unbounded maximum and absorbs all surplus.
3. Accept that content with no interior break point — a URL, a path, wide-script text — floors its column at its full natural width and clips below that. The absence of a wide-script break rule is a limitation of the shared wrapping primitive and is out of scope here.
4. A single-word heading has no interior break point, so its narrowest form is the whole heading. That, and not a heading-specific rule, is what keeps it from wrapping.

**Note on scope boundary with W-13.** Measurement and clipping share no code and have disjoint failure modes, so they are separate items despite both belonging to the same plan work unit.

**Note on measurement imprecision.** Every cell is re-rendered at its final allocated width regardless, so a poorly chosen narrow probe distorts column *sharing* without corrupting *output*. Fix the concrete probe width against one rigid and one elastic case.

**References.**
- **Spec section** — [feature-specification.md#coordinations](feature-specification.md#coordinations), "With text measurement and wrapping"; [feature-specification.md#edge-cases-and-failure-modes](feature-specification.md#edge-cases-and-failure-modes), the single-long-word and no-interior-break rows.
- **Committed mechanic** — [artifacts/feature-technical-notes.md](artifacts/feature-technical-notes.md), `T4` for the circularity and why a sentinel probe is unsafe; `T1` for the narrowest-form definition; `T3` for the single-word heading.

**Tests.**
- Unit: **no probe is ever issued above the content budget.** Assert on the widths actually requested.
- Unit: a rigid case yields the same value at both probes; an elastic case yields a different pair.
- Unit: a single-word heading's narrowest form equals the heading's full width.
- Unit: a hyphenated word's narrowest form is its longest inter-hyphen run, not the whole word.
- Unit: a wide-script string and a URL each floor their column at full natural width.

**Acceptance criteria.**
- [ ] No sentinel or unbounded probe is issued anywhere.
- [ ] The narrowest form comes from the library's own wrapping, not a reimplemented tokenizer.
- [ ] Rigid and elastic content are both measured correctly.

**Depends on.** `W-10.`

## W-15 — Render pipeline, padding only

**Summary.** Deliver `Table.__colorized_str__(ctx)` end to end with padding only — no rulers, no border. Width resolution, chrome and ladder, measurement, allocation, **rendering each cell *at* its allocated width rather than render-then-wrap**, clip-and-pad, row height, line assembly. The layout engine is reached by a deferred import inside the method, matching the existing precedent. See plan: Work Unit 6, D-8, D15, D-19, D27, D14, D28.

**Description.**
1. Resolve the width: the construction-time argument if given, else the render context's width, else the theme's fallback width.
2. Compute chrome and apply the ladder (W-1, W-2); measure (W-14); allocate (W-3, W-4).
3. **Render each cell at its allocated width**, not render-then-wrap. A rendered block whose lines are already positioned is destroyed by re-wrapping.
4. Clip and pad every cell to exactly its column width (W-13).
5. Row height is the tallest cell; shorter cells sit at the top.
6. Assemble lines with padding only at this stage.
7. Reach the layout engine through a deferred import inside `__colorized_str__`, byte-for-byte the arrangement an existing construct already uses.

**References.**
- **Spec section** — [feature-specification.md#primary-flow](feature-specification.md#primary-flow) steps 3–8; [feature-specification.md#alternate-flows-and-states](feature-specification.md#alternate-flows-and-states), "Content narrower than the space available" and "Output is not going to a terminal".
- **Committed mechanic** — [artifacts/feature-technical-notes.md](artifacts/feature-technical-notes.md), `T4`.

**Tests.**
- Integration: a padded table renders a rectangular block through the standard context fixture.
- Unit: a table narrower than its budget stays narrow and does not stretch.
- Unit: the construction-time width overrides the context width, which overrides the fallback.
- Unit: short cells sit at the top of a tall row.
- Use the existing screen comparator deliberately — it **raises** on rows of unequal display width, so it asserts the invariant rather than merely comparing.

**Acceptance criteria.**
- [ ] A padded table renders correctly end to end.
- [ ] Cells are rendered at their allocated width, never re-wrapped afterwards.
- [ ] The width-resolution precedence is as specified.

**Depends on.** `W-2, W-4, W-10, W-13, W-14.`

## W-16 — Width-equality property harness

**Summary.** Deliver the property harness over grids × widths × configurations, down to width 1, asserting the central invariant. Reused by W-18, W-20, W-21, W-23, W-24 and W-27. See plan: Work Unit 6, D-12.

**Description.**
1. Build the corpus from the specification's own edge-case table, which is already a curated list: empty grid, no columns, only empty rows, ragged rows, an all-empty column, explicit line breaks, wide and combining characters, a single long unbreakable token, a single-word heading, nested constructs.
2. Sweep widths from comfortable down to 1, and configurations across defaults, border off, suppressed rulers, zero padding, large padding, a stated width above the budget, and every column stated.
3. **Deliberately exclude** content carrying raw escape sequences or joined emoji: alignment is explicitly not guaranteed for those, so including them would fail the harness on a documented non-guarantee.

**Note on the assertion shape — this is the risk the plan flags.** The invariant is an **equality**: every line exactly as wide as every other, *and* that width no greater than the width given. Assert those as two separate assertions. The repository's one established property test asserts only an upper bound and therefore passes on a short line — which is precisely the double-width clipping defect W-13 exists to prevent. Do not copy that assertion.

**References.**
- **Spec section** — [feature-specification.md#outcome](feature-specification.md#outcome), the invariant paragraph; [feature-specification.md#edge-cases-and-failure-modes](feature-specification.md#edge-cases-and-failure-modes) for the corpus.

**Tests.**
- Property: every line's display width equals every other line's.
- Property: that width is no greater than the width given.
- Meta-test: a deliberately short line — one line one cell narrower than its siblings — **fails** the harness.

**Acceptance criteria.**
- [ ] Equality and upper bound are asserted separately.
- [ ] The meta-test proves the harness catches a short line.
- [ ] Escape sequences and joined emoji are excluded from the corpus with a short comment saying why.

**Depends on.** `W-15.`

## W-17 — Color resolution and the row-over-column crossing rule

**Summary.** Deliver the four table color paths, resolved through the theme's existing prefix inheritance, plus per-row and per-column `color=` and the crossing rule: **where a row color and a column color cross, the row wins**. See plan: Work Unit 6, D-22, D29, D7.

**Description.**
1. Define and resolve `msg/text:table/heading`, `msg/text:table/cell`, `msg/decoration:table/ruler` and `msg/decoration:table/border`, which join the existing path families rather than inventing a new one.
2. Apply a row's color beneath every cell on that row and a column's beneath every cell in that column.
3. Where both apply to the same cell, the row wins — tables are read along rows, and where both carry the heading color the choice is invisible anyway.
4. Accept either a resolved color or a color path in `color=`.

**References.**
- **Spec section** — [feature-specification.md#alternate-flows-and-states](feature-specification.md#alternate-flows-and-states), "A row and a column both carry a color"; [feature-specification.md#coordinations](feature-specification.md#coordinations), "With the theme".

**Tests.**
- Unit: a cell at a row/column color intersection carries the row's color, asserted through the comparator's color grid rather than its screen grid.
- Unit: the four paths resolve with prefix inheritance.
- Unit: both a color path and a resolved color are accepted.

**Acceptance criteria.**
- [ ] The four paths resolve and are documented.
- [ ] The crossing rule is pinned by test.

**Depends on.** `W-15.`

## W-18 — Degenerate and nested content rendering

**Summary.** Deliver the degenerate and nesting cases through the full pipeline: an **empty grid renders zero lines, not one blank line**; a grid with named columns but no content rows renders the heading row; an all-empty column is one cell wide; explicit line breaks are honored and a trailing break yields a trailing blank line; and a cell containing another table or other self-laying-out content is given its column width and renders within it. See plan: Work Unit 6, D17, D-17, D16, D27.

**Description.**
1. An empty grid, a grid with no columns, and a grid of only empty rows all render zero lines. This binds the table's own rendering only — what a general output routine does with empty content is unchanged.
2. A grid with named columns is non-empty even with no content rows.
3. Honor explicit line breaks; a trailing break yields a trailing blank line across the row, which is what file reads and captured output produce.
4. Give nested self-laying-out content its column's width so it lays itself out to fit, rather than being re-wrapped afterwards.

**References.**
- **Spec section** — [feature-specification.md#edge-cases-and-failure-modes](feature-specification.md#edge-cases-and-failure-modes), the degenerate rows.
- **Committed mechanic** — [artifacts/feature-technical-notes.md](artifacts/feature-technical-notes.md), `T4` — a nested table's borders sit at fixed offsets, so re-wrapping the rendered block destroys them.

**Tests.**
- Unit: an empty table yields zero lines. **Assert on line count, not on a joined string** — joining collides zero lines with one empty line.
- Unit: a heading-only table renders one row.
- Unit: an all-empty column measures one cell.
- Integration: nested table, highlighted snippet, markdown and rule cells each satisfy the W-16 harness.

**Acceptance criteria.**
- [ ] Zero lines and one empty line are distinguished by the assertion.
- [ ] Every nested content kind satisfies the equality harness.

**Depends on.** `W-15, W-16.`

## W-19 — No-raise and determinism suite

**Summary.** Deliver the assertion suite for the two global properties: **no input raises**, and the same table rendered twice is identical while rendering at one width then another matches the reverse order. See plan: Work Unit 6, D30, D-13, D1.

**Description.**
1. Assert the no-raise property **below the render context's catch-all**. The context catches every exception, logs it and returns a red inverse error string — so a suite that merely calls it and checks nothing raised is assertion-free and passes with the renderer completely broken.
2. Call the protocol method directly, or assert on the absence of the error output, or both.
3. Assert render-twice equality and width-order commutativity over the W-16 corpus.

**Note on why this is its own item.** It is defined by the *path* its assertions take rather than by a feature, and getting that path wrong yields a suite that looks green and proves nothing.

**References.**
- **Spec section** — [feature-specification.md#edge-cases-and-failure-modes](feature-specification.md#edge-cases-and-failure-modes), preamble; [feature-specification.md#alternate-flows-and-states](feature-specification.md#alternate-flows-and-states), "The same table rendered twice".

**Tests.**
- Property: no input raises, asserted below the catch-all.
- Property: rendering the same table twice produces identical output.
- Property: rendering at width A then B equals B then A.
- Meta-test: a deliberately broken renderer **fails** the no-raise suite rather than passing it.

**Acceptance criteria.**
- [ ] The no-raise assertion does not route through the catch-all.
- [ ] The meta-test proves the suite is not assertion-free.

**Depends on.** `W-15.`

## W-20 — Rulers, border and junction drawing

**Summary.** Deliver the full-grid default appearance — outer border, a ruler between every pair of columns and every pair of rows — plus per-row and per-column ruler weights, the per-table border override including turning it off, and plain-character substitution. **First point at which the specification's default rendering is correct.** See plan: Work Unit 7, D24, D8, D9, D7, D6.

**Description.**
1. Draw the full grid by default: passing only a grid yields an outer border and rulers between every pair of columns and rows.
2. Apply per-row and per-column ruler weights, and the per-table border override including absent.
3. A ruler belongs to the item **before** it, so a ruler declared on the last row or last column falls outside the table and is ignored. This is why a divider above a totals row goes on the row above it.
4. Derive every junction from the four edges meeting there (W-6) and look up its character through the private accessor (W-8).
5. Substitute plain characters where line-drawing is unavailable. Substitutes are one cell wide, so line count and every line's width are unchanged; only weight distinctions are lost.

**References.**
- **Spec section** — [feature-specification.md#alternate-flows-and-states](feature-specification.md#alternate-flows-and-states), "No configuration at all", "A divider partway down", "Columns grouped visually", "The terminal cannot draw line-drawing characters"; [feature-specification.md#primary-flow](feature-specification.md#primary-flow) step 9.
- **Committed mechanic** — [artifacts/feature-technical-notes.md](artifacts/feature-technical-notes.md), `T2`.

**Tests.**
- Integration: junction fidelity against the **W-7 oracle** over small tables built to realise each four-edge combination — never against the implementation's own lookup.
- Property: the W-16 harness holds across ruler and border lines, not only content lines.
- Unit: a ruler on the last row or last column is ignored.
- Unit: plain-character substitution changes neither line count nor any line's width.

**Acceptance criteria.**
- [ ] The zero-configuration table renders a full grid.
- [ ] Junctions are verified against the independent oracle.
- [ ] The equality harness holds for border and ruler lines.
- [ ] Plain substitution preserves geometry exactly.

**Depends on.** `W-8, W-15, W-16.`

## W-21 — Degradation ladder end to end, and the clipping-boundary sweep

**Summary.** Wire the ladder through the full render path and verify it as rendered output, then sweep the specification's edge-case table at every width from comfortable down to 1, under two themes. See plan: Work Unit 7, D23, D36, D28, D31.

**Description.**
1. Verify the ladder end to end as rendered output rather than as an arithmetic result: column rulers go first, then the border, then padding, then content clips.
2. Sweep every row of the specification's edge-case table across the full width range.
3. Run the entire sweep a second time under the multi-cell-overflow-marker theme from W-13. The shipped themes all carry a one-cell marker, so a single-theme sweep cannot see that defect class.

**Note on scope boundary with W-20.** Junction fidelity and ladder behavior are separable verifications with different oracles, so they are separate items.

**References.**
- **Spec section** — [feature-specification.md#edge-cases-and-failure-modes](feature-specification.md#edge-cases-and-failure-modes), the whole table.
- **Committed mechanic** — [artifacts/feature-technical-notes.md](artifacts/feature-technical-notes.md), `T1` and `T2`.

**Tests.**
- Property: from a comfortable width down to 1, the table stays rectangular and within its width at **every** stage.
- Property: every stage satisfies the W-16 equality harness.
- Property: the whole sweep passes under both the default theme and the multi-cell-marker theme.

**Acceptance criteria.**
- [ ] The ladder's order is verified against rendered output, not only against the cost model.
- [ ] The sweep passes under both themes.
- [ ] Every row of the specification's edge-case table is exercised.

**Depends on.** `W-13, W-20.`

## W-22 — Public exports, aliases and docstrings

**Summary.** Add `Table`, `Row`, `Column` and `TableWeight` to the string module's exports, mirror all four from the main output surface with alias documentation entries, and carry the weight-vocabulary note in the docstrings. See plan: Work Unit 8, D18, D-1, D-29.

**Description.**
1. Add the four names to the string module's `__all__`.
2. Mirror them from the output module with alias documentation entries, import entries and `__all__` entries, matching how the existing renderable constructs are mirrored.
3. Carry the weight-vocabulary note: the `TableWeight` docstring says the rule construct numbers its weights on a separate scale, and the rule construct's docstring says table weights are a distinct vocabulary.
4. The internals documentation page is a bare automodule directive and needs no edit.

**References.**
- **Spec section** — [feature-specification.md#coordinations](feature-specification.md#coordinations), "With the existing output routines"; [feature-specification.md#open-items](feature-specification.md#open-items), item 5.
- **Repo reference** — `yuio/io.py`, the existing re-import and alias block; `docs/source/internals/string.rst`.

**Tests.**
- The public-exports test passes. Note the private layout module is not scanned, because that test skips leading-underscore files.
- Doctest: docstring examples execute under sybil on the gated Python version.
- All three type checkers pass.

**Acceptance criteria.**
- [ ] All four names are reachable from both surfaces under the same names.
- [ ] The public-exports test passes with no allowlist entry added.
- [ ] Both weight vocabularies cross-reference each other in their docstrings.

**Depends on.** `W-12, W-20.`

## W-23 — No-wrap block marking and output integration — SHIP POINT

**Summary.** Mark the rendered block no-wrap before returning it, and verify the invariant survives the trip out through the general output routines and through nesting. **This closes the smallest viable user-visible slice: W-1 through W-23 ship together.** See plan: Work Unit 8, D-14.

**Description.**
1. Wrap the rendered block in a no-wrap region before returning it, matching the precedent an existing construct sets.
2. Without the marking, the general output routine strips trailing padding and background color — a ten-cell three-line block comes back with lines of 7, 9 and 1 cells.
3. Verify the marking survives nesting inside the stacking, indenting and wrapping constructs, and inside another table.

**Note on the full-suite gate.** This item is where the whole slice is gated: `poe test`, `poe lint`, and all three type-checker environments, plus the comment self-review pass over every file W-1 through W-23 touched.

**References.**
- **Spec section** — [feature-specification.md#coordinations](feature-specification.md#coordinations), "With the existing output routines".
- **Repo reference** — `yuio/string.py`, the no-wrap region markers and the marking precedent in the markdown construct.

**Tests.**
- Integration: the output routine preserves trailing padding and background color for a rendered table.
- Integration: the marking survives the stacking, indenting and wrapping constructs, and a table nested in a table. Indenting **widens** the block rather than folding it.
- Full suite, lint and all three type checkers pass.

**Acceptance criteria.**
- [ ] Trailing padding and background color survive the general output routine.
- [ ] The invariant holds through every nesting construct tested.
- [ ] The full gate passes.

**Depends on.** `W-21, W-22.`

## W-24 — Alignment layer

**Summary.** Deliver an `Align` enum with left, right and centered, and a keyword-only `align=` field on `Column`, with left remaining the default. Alignment applies **per line**, except that a pre-laid-out block is aligned as a unit. See plan: Work Unit 9, D5, D-16, D-25.

**Description.**
1. Add the enum and the field. Left remains the default, so existing call sites need no change and the addition is source-compatible.
2. Align **per line** for content the table wrapped itself — that is what reads correctly for prose and numbers.
3. Align a **pre-laid-out block as a unit**, preserving its internal geometry. Aligning such a block per line shifts its border rows independently of its content rows and destroys it — the same failure the render-at-a-width rule exists to prevent, arriving from the other direction. The two kinds are distinguishable from the block itself, so no new type inspection is needed.

**Note on why this is not split.** Separating the field from its application would leave a stub field that does nothing, which fails the vertical-slice rule.

**References.**
- **Spec section** — [feature-specification.md#alternate-flows-and-states](feature-specification.md#alternate-flows-and-states), "No configuration at all"; [feature-specification.md#primary-flow](feature-specification.md#primary-flow) step 6.
- **Committed mechanic** — [artifacts/feature-technical-notes.md](artifacts/feature-technical-notes.md), `T4`, on why a pre-laid-out block cannot be re-flowed.

**Tests.**
- Unit: per-line alignment for plain multi-line text.
- Integration: a right-aligned nested table keeps its borders vertical — aligned as a unit, not per line.
- Property: the W-16 equality harness is unchanged under every alignment.
- Unit: existing call sites need no change.

**Acceptance criteria.**
- [ ] Left remains the default and the addition is source-compatible.
- [ ] A pre-laid-out block survives right and centered alignment intact.
- [ ] The equality harness holds under every alignment.

**Depends on.** `W-23.`

## W-25 — Number predicate

**Summary.** Deliver the conservative predicate for "renders as a number": an optional sign, ASCII digits, at most one decimal point, and nothing else. Thousands separators, exponent notation, infinities, trailing units and non-ASCII digits are excluded. See plan: Work Unit 10, D-26.

**Description.**
1. Implement the predicate over a cell's rendered plain text, stripped of surrounding whitespace.
2. Accept a leading sign, ASCII digits and at most one decimal point. A leading point and a trailing point both count.
3. Exclude everything else, deliberately. Widening later only causes more columns to align, which is additive; narrowing would re-align columns that previously aligned.
4. This is a pure function over strings with no rendering involved.

**Note on the plan's deferral record.** An earlier deferral listed inferred and decimal alignment as blocked on this predicate. That deferral's reopening trigger has fired — the predicate is defined — and the plan's records have been updated accordingly. No confirmation is needed before starting.

**References.**
- **Spec section** — [feature-specification.md#edge-cases-and-failure-modes](feature-specification.md#edge-cases-and-failure-modes), the mixed-column row.

**Tests.**
- Unit: a labelled case table covering signs, a leading point and a trailing point.
- Unit: each excluded form is named individually — separators, exponents, infinities, units, non-ASCII digits — so a future widening must change a labelled row rather than slip through.

**Acceptance criteria.**
- [ ] Every accepted and excluded form is pinned by a named case.
- [ ] The predicate is a pure function requiring no render context.

**Depends on.** `None.`

## W-26 — Inferred alignment

**Summary.** Deliver `Align.INFERRED`: column alignment inferred from content, falling back to left where a column mixes numeric and non-numeric cells. Cells carrying the heading color and empty padding cells are ignored, and the heading exclusion compares the color **as stored**, not as resolved. See plan: Work Unit 10, D21, D-24, D-26.

**Description.**
1. Decide inference once per column, not per cell — deciding per cell produces visibly ragged columns exactly when the data is messy.
2. Exclude cells carrying the heading color and empty cells inserted to pad short rows.
3. **Compare the color as stored on the description**, not the color it resolves to. Resolved colors collapse to equal on a theme defining neither path, which would make the exclusion catch all cells or none. Comparing the stored value also generalises: a hand-written stacked heading row gets the same exclusion the sugar gets.
4. Where no cell counts, fall back to left rather than producing an undefined alignment.

**References.**
- **Spec section** — [feature-specification.md#edge-cases-and-failure-modes](feature-specification.md#edge-cases-and-failure-modes), the mixed-column row; [feature-specification.md#alternate-flows-and-states](feature-specification.md#alternate-flows-and-states), "Several heading rows, or a heading column".

**Tests.**
- Unit: an all-numeric column infers decimal alignment; a mixed column falls back to left.
- Unit: heading-colored and empty padding cells are excluded from the decision.
- Unit: a table whose heading and cell colors resolve identically still excludes the heading row.
- Unit: the vacuous case where no cell counts falls back to left.

**Acceptance criteria.**
- [ ] The exclusion works on a theme where heading and cell colors resolve identically.
- [ ] A hand-written heading row is excluded the same way the sugar's is.
- [ ] The vacuous case is defined and tested.

**Depends on.** `W-24, W-25.`

## W-27 — Decimal alignment and decimal-aware column measurement

**Summary.** Deliver `Align.DECIMAL` plus the column-width rule it needs: the widest integer part, plus the point, plus the widest fractional part — which **exceeds the column's longest line** and therefore feeds back into measurement, not only placement. See plan: Work Unit 10, D-26.

**Description.**
1. Align numeric cells on the decimal point within their column.
2. Measure a decimal-aligned column as the widest integer part including sign, plus one for the point where any cell has one, plus the widest fractional part.
3. That total exceeds the column's longest single line, so this is a change to the measurement layer (W-14) and not only to the placement layer.
4. Where the budget forces the column below its decimal-aware width, the equality invariant still holds — clipping takes over as everywhere else.

**Note on scope boundary with W-26.** Split because decimal alignment changes what a column *measures*, not only how a cell is *placed*, so its verification lands in the measurement path rather than the alignment path.

**References.**
- **Spec section** — [feature-specification.md#open-items](feature-specification.md#open-items), item 4, on the separate measurement of integer and fractional parts.
- **Committed mechanic** — [artifacts/feature-technical-notes.md](artifacts/feature-technical-notes.md), `T1`, the sizing rule this measurement feeds.

**Tests.**
- Unit: a decimal column's measured width exceeds its longest single line by the expected amount.
- Unit: points align across every numeric cell in the column.
- Property: the W-16 equality harness holds at every width, including where the budget forces the column below its decimal-aware width.

**Acceptance criteria.**
- [ ] Decimal-aware measurement feeds the allocator, not just the renderer.
- [ ] Points align across the column.
- [ ] The equality harness holds under budget pressure.

**Depends on.** `W-14, W-24, W-25.`
