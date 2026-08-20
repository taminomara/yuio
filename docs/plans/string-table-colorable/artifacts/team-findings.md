# Team Findings: Table rendering for lazily-formatted strings

Companion to [../feature-specification.md](../feature-specification.md).

**Review team (3):** `junior-developer` (generalist stress-test, 24 findings), `edge-case-explorer` (boundary and degenerate inputs, 30 findings), `test-engineer` (falsifiability of the spec's commitments, 10 defect classes plus 4 fixture gaps). All three reviewed the same draft in parallel. Where two or three reached the same finding independently, that is recorded — independent convergence is the strongest signal in the set.

Several reviewers **executed the library's wrapping and measurement primitives** rather than reasoning about them. Those results are marked verified and carry codebase trust class; the load-bearing ones were re-executed during synthesis and are marked again there.

Every finding lists the decisions it affects, the technical notes it affects, and the specification sections it changed, so this log can be walked against [decision-log.md](decision-log.md) and [feature-technical-notes.md](feature-technical-notes.md) in either direction.

34 findings from the review pass (F1–F34), 13 from the synthesis pass (F35–F47).

## Major findings

### F1: Inferred alignment can never fire on a table with column names

- **Raised by:** `junior-developer`, `edge-case-explorer`, `test-engineer` — three-way independent convergence
- **Finding:** [D3](decision-log.md#d3-headings-are-an-authoring-convenience-not-a-structural-concept) makes a heading an ordinary row, so a heading like "Qty" is a cell in its column. [D5](decision-log.md#d5-alignment-choices-and-what-inference-means) requires *every* cell in a column to render as a number. A heading is not a number, so inference falls back to left alignment in every named table — the commonest shape there is. The same mechanism fires on ragged grids, where padding cells silently re-align a column. Two settled decisions in direct collision; the spec asserted both.
- **Resolved by:** user input → [D21](decision-log.md#d21-inference-ignores-heading-colored-and-empty-cells). Cells carrying the heading color and empty padding cells are excluded from the decision.
- **Affected decisions:** D21 (new), D5
- **Affected tech-notes:** —
- **Changed in spec:** Edge cases and failure modes

### F2: The width budget never accounted for borders, rulers, or padding

- **Raised by:** `junior-developer`, `edge-case-explorer`, `test-engineer` — three-way convergence
- **Finding:** The draft said "the remaining width is shared" without ever saying what it remained after. Padding appeared in the spec body zero times. Consequently a column's width was undefined — content only, content plus padding, or content plus padding plus ruler — and the headline promise held only by accident. The table would have been over-wide by roughly three cells per column on every line.
- **Resolved by:** user input → [D22](decision-log.md#d22-a-stated-column-width-measures-content-cells-only). Chrome is subtracted first; a stated width measures content cells only.
- **Affected decisions:** D22 (new)
- **Affected tech-notes:** T1
- **Changed in spec:** Terms, Primary flow

### F3: No minimum viable table width, and four commitments jointly unsatisfiable below it

- **Raised by:** `junior-developer`, `edge-case-explorer`, `test-engineer` — three-way convergence
- **Finding:** Chrome costs roughly three cells per column plus one. At the default fallback width of 80, a 20-column table leaves under one cell of content per column; past 27 columns the frame alone exceeds the budget. There, "rectangular", "within its width", "no column dropped", and "content clipped rather than omitted" cannot all hold. Reachable in practice — the repository's default test context width is 20 (`test/conftest.py:85`). The background research had explicitly asked for both a policy and a minimum width; the draft recorded the policy and dropped the width.
- **Resolved by:** user input → [D23](decision-log.md#d23-below-the-structural-minimum-chrome-is-shed-in-a-stated-order). Chrome sheds in a stated order before content is clipped.
- **Affected decisions:** D23 (new), D10
- **Affected tech-notes:** T1
- **Changed in spec:** Outcome, Edge cases and failure modes

### F4: The default appearance of a table was never stated

- **Raised by:** `junior-developer` (two findings), corroborated by `edge-case-explorer`
- **Finding:** Nothing said what a table with no configuration draws. A reader finished the spec unable to picture the output of the commonest call, and an implementer would have chosen a default nobody reviewed. Related: the per-table border override was described only in the decision log, and [D7](decision-log.md#d7-border-appearance-comes-from-the-theme-with-a-per-table-override) rejects a simpler design *because* it strands the borderless case — so borderless was evidently supported and never committed to.
- **Resolved by:** user input → [D24](decision-log.md#d24-the-default-appearance-is-a-full-grid). Full grid by default; the border override, including off, is now in the spec body.
- **Affected decisions:** D24 (new), D7
- **Affected tech-notes:** —
- **Changed in spec:** Alternate flows and states, Primary flow

### F5: Clipping was a global fallback, but overflow happens per cell

- **Raised by:** `edge-case-explorer` — **verified by execution**
- **Finding:** Clipping triggered only when the budget could not fit the narrowest form of every column. But content that lays itself out is returned *intact* when it exceeds the width it was given: a 19-cell no-break block asked to fit 5 comes back 19 wide. Highlighted snippets, formatted text, links, rules and both document renderers all produce such content. So a cell holding a highlighted snippet would overflow its column **in a table that fits comfortably**, shifting every border to its right. A global trigger cannot protect a local violation.
- **Resolved by:** evidence → [D28](decision-log.md#d28-clipping-is-a-per-cell-guarantee-not-a-fallback-mode). Clipping is a per-cell guarantee holding in every table at every width. Re-verified at synthesis: `break_long_nowrap_words` defaults to `False`, so the 19-at-5 result reproduces exactly.
- **Affected decisions:** D28 (new), D10
- **Affected tech-notes:** T4 (new)
- **Changed in spec:** Primary flow, Edge cases and failure modes

### F6: Width-sensitive content was to be wrapped after rendering, which destroys it

- **Raised by:** `edge-case-explorer`, corroborated by `junior-developer`
- **Finding:** The draft said every cell is "wrapped to its column's final width". A rendered table is a block whose borders sit at fixed offsets; re-wrapping folds those lines and ruins it. The same applies to formatted text and highlighted code. The distinction already exists in the codebase — the wrapping construct renders inner content *at* a reduced width rather than wrapping afterwards. The draft conflated the two operations. Nested tables also create a measurement circularity the draft never addressed.
- **Resolved by:** evidence → [D27](decision-log.md#d27-cells-are-rendered-at-a-width-not-wrapped-afterwards) and T4.
- **Affected decisions:** D27 (new)
- **Affected tech-notes:** T4 (new)
- **Changed in spec:** Primary flow, Edge cases and failure modes

### F7: "Longest unbreakable word" is false, and T3's whole argument rested on it

- **Raised by:** `edge-case-explorer` — **verified by execution**
- **Finding:** The library's wrapping breaks long words by default, so no word is unbreakable and every column's narrowest form would be one cell. That makes T3's conclusion false — and [D4](decision-log.md#d4-no-special-minimum-width-for-heading-text) was decided *on* T3's argument. Separately, defining the narrowest form by word boundaries floors columns of space-free content (file paths, URLs, hashes) at their full natural width, while treating wide-script text as one enormous word when wrapping can in fact break it.
- **Resolved by:** evidence. The narrowest form is now defined operationally — the smallest width at which content wraps without breaking mid-word — which fixes both directions. T3 was rewritten around what actually holds, and its recommendation of the no-wrap control now carries the cost that control imposes. Re-verified at synthesis: `break_long_words` defaults to `True`, and a 20-character word at width 5 comes back as four broken lines.
- **Affected decisions:** D4 (rationale preserved, mechanism corrected)
- **Affected tech-notes:** T1, T3
- **Changed in spec:** Edge cases and failure modes

### F12: The sharing weight was to be built but not exposed, contradicting its own deferral

- **Raised by:** `junior-developer`, `edge-case-explorer`, `test-engineer` — three-way convergence
- **Finding:** T1 said the weight "is written as a parameter even though only the uniform setting is exposed", while the Deferred table listed caller-controlled weighting as deferred for want of a described need. The two documents said opposite things. Reviewers noted the background research applied the opposite standard to a comparable item, judging an off-by-default flag "dead code by another name". Textbook unexposed generality justified by future extension — and "can be introduced without restructuring" is an argument for *not* building it.
- **Resolved by:** evidence → the parameter is not built in any form. T1 says so explicitly; the deferral stands with its trigger.
- **Affected decisions:** —
- **Affected tech-notes:** T1
- **Changed in spec:** Deferred (YAGNI)

### F13: No precedence where a colored row crosses a colored column

- **Raised by:** `junior-developer`
- **Finding:** Both colors apply beneath the same cell at every intersection, with no stated winner. Not a corner case — it is cell zero of any table having both a heading row and a heading column, which is exactly the pair [D3](decision-log.md#d3-headings-are-an-authoring-convenience-not-a-structural-concept) and [D12](decision-log.md#d12-both-rows-and-columns-may-carry-a-color) exist to support.
- **Resolved by:** evidence → [D29](decision-log.md#d29-where-a-row-and-a-column-color-cross-the-rows-color-wins). Rows win, since tables are read along rows; where both carry the heading color the choice is invisible anyway.
- **Affected decisions:** D29 (new), D12
- **Affected tech-notes:** —
- **Changed in spec:** Alternate flows and states

### F14: A stated width larger than the budget demanded two impossible things at once

- **Raised by:** `junior-developer`, `edge-case-explorer`, `test-engineer` — three-way convergence
- **Finding:** The edge-case row for a stated width larger than the available width required both "keeps its stated width" and "within its width". Those conflict in exactly the case the row was titled after, since when one column alone exceeds the budget there are no other columns left to absorb the loss. Also unaddressed: every column stated, summing to less or more than the budget.
- **Resolved by:** evidence → [D31](decision-log.md#d31-a-stated-width-is-a-request-the-budget-overrides). A stated width is a request the budget overrides. Unspent surplus leaves the table narrower than its budget; a shortfall clips.
- **Affected decisions:** D31 (new)
- **Affected tech-notes:** T1
- **Changed in spec:** Edge cases and failure modes

### F24: A stated width narrower than the column's content satisfied only one of two rules

- **Raised by:** `edge-case-explorer`
- **Finding:** T1 set columns with a stated width aside at that width, while T3 claimed no column is ever narrower than its longest unbreakable content. A stated width of 5 on a column holding a 12-cell token satisfies exactly one of those. Neither document resolved it. A stated minimum exceeding a stated maximum was likewise unaddressed.
- **Resolved by:** evidence → [D31](decision-log.md#d31-a-stated-width-is-a-request-the-budget-overrides). The stated width wins and the content clips; a stated minimum beats a stated maximum.
- **Affected decisions:** D31 (new)
- **Affected tech-notes:** T1, T3
- **Changed in spec:** Edge cases and failure modes

### F15: "Alignment holds" was an overclaim

- **Raised by:** `edge-case-explorer` — **verified by execution**
- **Finding:** The spec asserted widths are measured in terminal cells "so alignment holds". Two reachable classes break it. A raw escape sequence in a plain string survives into the output and measures at its literal length — five cells measured, zero drawn — so the row falls short and everything to its right shifts; realistic, since the library ships a subprocess module and captured output carries such sequences. And joined emoji measure six where a terminal draws two, which the width primitive documents as a known limitation. The spec was asserting an invariant its own foundation disclaims.
- **Resolved by:** evidence → [D32](decision-log.md#d32-alignment-assumes-content-free-of-escape-sequences). Stated as an assumption rather than a guarantee.
- **Affected decisions:** D32 (new)
- **Affected tech-notes:** —
- **Changed in spec:** Edge cases and failure modes

### F16: "Renders nothing" was not assertable, and "empty" was undefined

- **Raised by:** `test-engineer`, corroborated by `edge-case-explorer`
- **Finding:** The repository's golden serialiser joins rendered lines with newlines, so zero lines and one empty line serialise identically — two existing golden files demonstrate this today. A golden test for the empty table would pass under either behavior. Separately, "empty" was undefined across four candidate grids, and the sharpest — zero rows *with column names* — was a direct contradiction: [D3](decision-log.md#d3-headings-are-an-authoring-convenience-not-a-structural-concept) says naming adds a row, [D17](decision-log.md#d17-an-empty-table-emits-nothing) said no headings render.
- **Resolved by:** evidence → [D17](decision-log.md#d17-an-empty-table-emits-nothing) restated at the output surface: nothing is emitted to the stream, not a blank line. Naming columns makes a grid non-empty. (The decision record itself still carried the contradicted "no headings" wording until synthesis — see F45.)
- **Affected decisions:** D17
- **Affected tech-notes:** —
- **Changed in spec:** Edge cases and failure modes

### F18: Immutability was enforced at the surface and defeated through the caller's reference

- **Raised by:** `edge-case-explorer`
- **Finding:** [D1](decision-log.md#d1-tables-are-built-once-and-never-mutated) exists so a table cannot render differently twice, but the grid is the caller's own sequence and the caller still holds it. Mutation is also the only route to a self-referential cell, the one path to unbounded recursion in an otherwise finite layout.
- **Resolved by:** evidence → [D26](decision-log.md#d26-the-grid-is-captured-at-construction).
- **Affected decisions:** D26 (new), D1
- **Affected tech-notes:** —
- **Changed in spec:** Primary flow

### F19: The weight vocabularies collide with existing ones

- **Raised by:** `junior-developer`
- **Finding:** "Ruler" already names the standalone horizontal rule in this codebase, with weights numbered zero through two, while table rulers use absent, light and strong — two meanings and two scales. "Heading" also already names an unrelated function on the output surface (`yuio.io.heading`).
- **Resolved by:** evidence → [D25](decision-log.md#d25-table-rulers-are-separate-vocabulary-from-the-existing-horizontal-rule) plus a Terms section, since the vocabularies cannot be unified without changing existing behavior. Recorded as Open item 5 so it stays visible.
- **Affected decisions:** D25 (new)
- **Affected tech-notes:** —
- **Changed in spec:** Terms, Open items

### F20: Junctions cannot be checked against the implementation's own lookup

- **Raised by:** `test-engineer`
- **Finding:** Testing junction characters by storing what the implementation produced would record the known-wrong entry as expected output, since sample and implementation share a faulty source. Nothing else would have caught that entry, and T2's claim that no combination produces an inconsistent corner is unfalsifiable without an independent mapping.
- **Resolved by:** evidence. T2 now states the requirement; Open item 1 carries it in behavioral terms.
- **Affected decisions:** D6
- **Affected tech-notes:** T2
- **Changed in spec:** Open items

### F22: Render stability and determinism were rationale, never commitments

- **Raised by:** `test-engineer`, corroborated by `edge-case-explorer`
- **Finding:** [D1](decision-log.md#d1-tables-are-built-once-and-never-mutated)'s rationale names the defect it prevents but the spec turned it into a construction-surface fact — a type-level claim, not an observable. The observable form is cheap and was missing. Separately, uniform sharing of a budget that does not divide evenly leaves a remainder with no stated recipient, which matters because renderer output is pinned with golden files.
- **Resolved by:** evidence → render stability is now a stated behavior in D1 and in the spec; [D33](decision-log.md#d33-widths-are-whole-cells-and-the-remainder-is-deterministic) fixes the remainder.
- **Affected decisions:** D33 (new), D1
- **Affected tech-notes:** T1
- **Changed in spec:** Alternate flows and states, Edge cases and failure modes

### F25: The no-failure property was implied, never stated

- **Raised by:** `test-engineer`
- **Finding:** A section titled "Edge cases and failure modes" listed ten situations and zero failures, implying a total property — constructing and rendering any grid never raises — that a test author would have to guess at.
- **Resolved by:** evidence → [D30](decision-log.md#d30-no-input-causes-a-failure), stated at the head of the table.
- **Affected decisions:** D30 (new)
- **Affected tech-notes:** —
- **Changed in spec:** Edge cases and failure modes

### F26: Empty columns would measure zero

- **Raised by:** `edge-case-explorer` — **verified by execution**
- **Finding:** An empty string measures zero, so a column whose cells are all empty has both bounds at zero and the table gains a zero-width column. The background research records this as a shipped defect elsewhere: comfy-table fixed exactly this, because empty columns measuring zero caused tables to exceed their stated dimensions. Reachable through a column of optional values absent in one run, or through the padding cells added to ragged rows.
- **Resolved by:** evidence → no column is narrower than one cell, stated in the spec and in T1.
- **Affected decisions:** —
- **Affected tech-notes:** T1
- **Changed in spec:** Primary flow, Edge cases and failure modes

### F30: Mechanics were leaking into three sections

- **Raised by:** `junior-developer`, `edge-case-explorer`, `test-engineer` — three-way convergence
- **Finding:** Primary flow steps 4–5 narrated the sizing loop's internal states rather than its outcomes, inviting tests against unobservable intermediate measurements. Open items 1–2 described a character-table entry and a lookup removed during a refactor, including which file was being concurrently edited — repository scheduling, not behavior. T1's weight-parameter note was forward-compatibility plumbing (see F12).
- **Resolved by:** evidence → all three rewritten. Primary flow states outcomes; Open items 1–2 state the behavioral prerequisite with the mechanism left to T2. (A fourth instance of the same class survived in Open item 3 until synthesis — see F44.)
- **Affected decisions:** —
- **Affected tech-notes:** T1, T2
- **Changed in spec:** Primary flow, Open items

### F31: Naming columns widens the grid; column descriptions do not

- **Raised by:** `edge-case-explorer`
- **Finding:** Because names form a row, five names over three-cell rows produce a five-column table, while five column *descriptions* over three-cell rows produce three columns. Two adjacent authoring surfaces on the same axis, opposite behavior for the same shape of mistake — derivable from two decisions but stated nowhere.
- **Resolved by:** evidence → stated in the spec.
- **Affected decisions:** D3, D16
- **Affected tech-notes:** —
- **Changed in spec:** Alternate flows and states

## Minor edits

- **F8:** Decimal alignment needs more width than a column's longest line, since integer and fractional parts are measured separately, and "renders as a number" is undefined across signs, separators, exponents, infinities and units — `edge-case-explorer`, `test-engineer` — recorded as Open item 4 rather than settled, since it needs a predicate the maintainer has not specified. — **Decisions:** D5, D21 · **Notes:** — · **Spec:** Open items
- **F9:** The heading sugar was thought to shift caller-supplied row descriptions by one — `junior-developer`, `edge-case-explorer` — investigated and **not a defect**: D3 already prepends a row description alongside the row, so nothing shifts. The spec now says so explicitly, since two reviewers independently expected the bug. — **Decisions:** D3 (confirmed, unchanged) · **Notes:** — · **Spec:** Alternate flows and states
- **F10:** A ruler declared on the last row is silently ignored, which made the advertised totals-row path a trap — `junior-developer` — spec now says the divider goes on the row above. — **Decisions:** D9 · **Notes:** — · **Spec:** Alternate flows and states
- **F11:** Suppressed rulers change the chrome budget — `edge-case-explorer` — T1 now counts only rulers actually drawn. — **Decisions:** — · **Notes:** T1 · **Spec:** Alternate flows and states
- **F17:** "Override for one render" contradicted construction-time configuration — `test-engineer` — reworded to "for one construction" in the spec (and, at synthesis, in D7 itself — see F36). — **Decisions:** D7 · **Notes:** — · **Spec:** Coordinations
- **F21:** D1 cited 14 lazily-formatted constructs; the file has 15 — `junior-developer` — corrected; the conclusion is unaffected. Re-counted at synthesis: 15 concrete subclasses of the lazily-formatted base. — **Decisions:** D1 · **Notes:** — · **Spec:** —
- **F23:** Padding has no stated upper bound and is multiplied by column count — `edge-case-explorer` — recorded as Open item 6. — **Decisions:** D13 · **Notes:** T1 · **Spec:** Open items
- **F27:** D12's rationale cited symmetry, a YAGNI anti-pattern this spec's own bar would have cut — taking the heading sugar with it — `junior-developer` — rationale corrected to the real forcing function. — **Decisions:** D12, D20 (the same test applied and passed: naming symmetry is not build-surface symmetry) · **Notes:** — · **Spec:** —
- **F28:** A trailing line break in cell content yields a blank line across that row — `edge-case-explorer` — stated rather than left implicit, since it is what file reads and captured output produce. — **Decisions:** — · **Notes:** — · **Spec:** Edge cases and failure modes
- **F29:** Clipping mid-way through a double-width character leaves a line short rather than long — `edge-case-explorer`, verified — spec now requires padding back to exactly the column width. — **Decisions:** D28 · **Notes:** — · **Spec:** Edge cases and failure modes
- **F32:** Nested tables were committed as a spec'd behavior with no recorded need and the highest testing cost in the document — `junior-developer`, `test-engineer` — kept, since cells accepting any printable content makes nesting fall out rather than being added, but T4 now carries the measurement rule that made it expensive. — **Decisions:** D27 · **Notes:** T4 · **Spec:** Edge cases and failure modes
- **F33:** The claim that a table is accepted anywhere lazily-formatted content is accepted is untrue for single-line surfaces such as prompts and status lines — `junior-developer` — scoped to multi-line surfaces, with single-line ones added to Out of scope. — **Decisions:** D18 · **Notes:** — · **Spec:** Coordinations, Out of scope
- **F34:** The blocking wrapping defect named by the background research was discharged silently — `edge-case-explorer`, verified fixed in the working tree — noted so the discharge is on the record. Re-verified at synthesis: the two counterexamples the research recorded now wrap within their requested width. — **Decisions:** — · **Notes:** — · **Spec:** —

## Synthesis-pass findings

Raised by the synthesising facilitator against the reviewed draft, not by the three reviewers. Each was applied to the four artifacts directly.

- **F35:** Coordinations promised that a table wraps text *identically* to the library's standalone wrapping at the same width. Standalone wrapping breaks long words by default (F7, verified), while T3 and D28 require that a table never break a word across lines and clip instead. Three settled items against one loose sentence — the sentence was the error. Coordinations now states the one exception, and D28 records the no-mid-word-break clause in its outcome. — **Decisions:** D28 · **Notes:** T1, T3 · **Spec:** Coordinations
- **F36:** D7's outcome still read "override the border for one render", the exact wording F17 corrected in the spec. Corrected in the decision record, which is the copy an implementer reads. — **Decisions:** D7 · **Notes:** — · **Spec:** —
- **F37:** D4's rationale still rested on "no column shrinks below its longest unbreakable word", the mechanism F7 refuted and T3 replaced. The conclusion survives on T3's replacement mechanism; the rationale wording is corrected so the two documents no longer disagree. — **Decisions:** D4 · **Notes:** T3 · **Spec:** —
- **F38:** Three citations to the background research did not resolve against it. D8 claimed the research records that no surveyed library offers per-cell borders (it records nothing about border granularity); D16 claimed every surveyed library pads ragged rows (it records nothing about ragged rows); D4 cited the ten-implementation, three-specification corroboration count, which belongs to the *maximum* measurement rule, not the minimum. All three were corroborating rather than load-bearing, so the decisions stand with the citations withdrawn or narrowed. — **Decisions:** D4, D8, D16 · **Notes:** — · **Spec:** Deferred (YAGNI)
- **F39:** D10 cited two implementations as corroborating clipping; the research records the second as decrementing widths and then wrapping, not truncating. Replaced with the implementation the research does record as truncating, keeping the claim at two independent sources. — **Decisions:** D10 · **Notes:** — · **Spec:** —
- **F40:** Open item 2 said the character-selection capability "was deferred during a refactor rather than rejected, so restoring it is expected". The research records the opposite: the accessor system was introduced and then *deliberately deleted* a month later, so restoring it re-opens a decision rather than filling a gap. The open item now states the decision that has to be taken, and T2 carries the provenance. — **Decisions:** D6 · **Notes:** T2 · **Spec:** Open items
- **F41:** The spec's Summary miscounted twice. The provenance split was inverted — 14 decisions rest on the maintainer's direction and 19 on conventions and review evidence, not the reverse — and 34 findings are recorded, not 32. Both counts are now derivable from the logs, and the decision log carries the provenance list so the split can be checked. — **Decisions:** — · **Notes:** — · **Spec:** Summary
- **F42:** Primary flow stated a column's lower bound as "the narrowest it can be without a cell overflowing it". Under the library's default wrapping no cell ever overflows, so that phrasing puts every column's floor at one cell and contradicts T1 and T3. Restated as the narrowest width at which no word is broken across lines. — **Decisions:** — · **Notes:** T1 · **Spec:** Primary flow
- **F43:** Two settled decisions were absent from the spec body while the Open items discussed their consequences. The alignment set (D5) was never listed although Open item 4 asks what "a number" means, and the padding value and its default (D13) were never stated although padding is defined in Terms, subtracted in Primary flow, shed in the degradation ladder, and questioned in Open item 6. Both are public vocabulary a caller types, so both belong in the spec. — **Decisions:** D5, D13 · **Notes:** — · **Spec:** Primary flow
- **F44:** Open item 3 carried "interacts with in-flight theme work" — repository scheduling, which is the class F30 removed from Open items 1–2. Restated as the behavioral prerequisite, with the verifiable part (the theme defines no table color path today) moved to D7 where file references are allowed. — **Decisions:** D7 · **Notes:** — · **Spec:** Open items
- **F45:** Every specification link to a decision recorded as a one-line "trivial" entry resolved to nothing, because those entries had no headings to anchor: D9, D13, D14, D15, D16, D17, D18, D20, D25, D26, D27 through D33 — 15 decisions and 21 broken links, including all six links in the Edge cases table's stated-width rows. D4's link to T3 also used the note's pre-rewrite title. Every decision is now a full entry with a heading, and the trivial/full split is gone. While promoting them, D17's record was found still asserting "no borders and no headings", the wording F16 corrected in the spec and which directly contradicts D3. — **Decisions:** D9, D13–D18, D20, D25–D33 (D17 substantively) · **Notes:** T3 · **Spec:** Terms, Primary flow, Alternate flows and states, Edge cases and failure modes, Coordinations, Open items
- **F46:** Terms said a table "picks one strong family, either heavy or double", which reads as a caller choice while the Deferred table defers exactly that choice and fixes one family for this version. D7 already places character choices with the theme, so Terms now says the theme's choice is what is in effect. — **Decisions:** D7 · **Notes:** T2 · **Spec:** Terms, Deferred (YAGNI)
- **F47:** Six decisions were referenced by no specification link at all (D4, D5, D8, D10, D12, D15), and several decision records claimed spec sections that did not in fact link them (D1, D3, D7, D21 understated; D13, D20 overstated). The behaviors were present in the spec; the trail from behavior to decision was not. Links added where a behavior is non-obvious, and every record's "Referenced in spec" field now matches the links that exist. — **Decisions:** D1, D3, D4, D5, D7, D8, D10, D12, D13, D15, D20, D21 · **Notes:** — · **Spec:** Primary flow, Alternate flows and states, Edge cases and failure modes

## Round-two findings (implementation planning)

Raised during `plan-implementation` round 1 by `software-architect`, `test-engineer` and `junior-developer`, and resolved by the maintainer. Recorded here so the `F#` citations added to D5, D24, D34, D35 and D36 resolve. Full detail, including the claim ledger these were consolidated from, is in [implementation-iteration-history.md](implementation-iteration-history.md).

### F48: D24's rationale claimed a cheaper default was one argument away

- **Raised by:** `junior-developer`
- **Finding:** D24's rationale closed with "both cheaper defaults remain one argument away". Neither is: the per-table override covers the outer border only, and rulers are per-row and per-column, so a padding-only or compact table needs one row description per data row. The false sentence supported nothing — D24's decision rests on unambiguous cell boundaries, which stands on its own.
- **Resolved by:** evidence. The sentence was struck. The decision is unchanged, and a table-level ruler default was deferred rather than added, because its only support was the sentence just disproved.
- **Affected decisions:** D24

### F49: The spec never named the default column alignment

- **Raised by:** `software-architect`
- **Finding:** The specification said "every column takes the default alignment" and neither it nor D5 named one. This was the schedule question for the whole feature: if the default were inferred, the default rendering path would depend on the undefined number predicate and nothing could ship.
- **Resolved by:** user input → the default is left. Inferred and decimal alignment become additive enum members once the predicate is defined, and the alignment layer moves below the first shippable slice.
- **Affected decisions:** D5

### F50: A technical note justified its measurement rule by an outcome the rule produces

- **Raised by:** `software-architect`, verified by execution
- **Finding:** T1 claimed its operational definition of the narrowest form avoided space-free content flooring a column at full width, and avoided wide-script text being treated as one unbreakable run. Measurement shows it produces both — a nine-character wide-script string floors at 18 cells, a URL at 44 — because the shared word separator recognises whitespace, hyphens and em-dashes only. The rule is correct; the justification attached to it was false.
- **Resolved by:** user input. The justification was struck and replaced with what the rule actually produces. The maintainer's framing scoped the cause out: the table chooses a break policy, and the primitive's missing wide-script rule is the primitive's concern.
- **Affected decisions:** D34 (new), D4
- **Affected tech-notes:** T1, T3

### F51: A technical note asked for a measurement that cannot be taken safely

- **Raised by:** `junior-developer` and `software-architect`, independently, both verified by execution
- **Finding:** T4 defined the widest form as what content renders to when unconstrained. There is no unconstrained width in this library, and probing at a large sentinel is unsafe rather than merely inelegant — a single elastic cell materialised a hundred million cells in thirty milliseconds. A rule measuring at infinity also allocates without bound, because such a column's maximum is always the whole budget.
- **Resolved by:** evidence → two bounded probes. Only one rule survives the memory constraint, so this was a forced correction rather than a choice.
- **Affected decisions:** D35 (new), D27
- **Affected tech-notes:** T4

### F52: The degradation ladder's first rung recovered no width

- **Raised by:** `junior-developer`
- **Finding:** The ladder's trigger is a width shortfall, and its first rung shed row rulers — horizontal lines, which consume no width. The rung recovered nothing, and it shed something the specification's own definition of chrome excludes, that definition being "everything that consumes width".
- **Resolved by:** user input → the ladder starts at column rulers and row rulers are never shed. The chrome definition stands as written.
- **Affected decisions:** D36 (new), D23
- **Affected tech-notes:** T1
