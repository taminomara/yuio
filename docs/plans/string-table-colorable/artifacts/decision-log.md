# Decision Log: Table rendering for lazily-formatted strings

Companion to [../feature-specification.md](../feature-specification.md).

Evidence trust classes follow the shared evidence rule: **codebase** is the trusted current-state anchor, **web** sits outside the trust boundary and needs corroboration, **provided** is user-supplied and gets interested-party scrutiny. The research report at `docs/research/table-layout-algorithm.md` is cited as `RR`; it is adversarially validated and carries its own per-claim evidence status.

Every entry carries the same four cross-reference fields, so the decision log, the findings log ([team-findings.md](team-findings.md)) and the technical notes ([feature-technical-notes.md](feature-technical-notes.md)) can be walked in either direction:

- **Driven by findings** — the `F#` entries that created or changed this decision.
- **Linked technical notes** — the `T#` entries whose mechanics this decision rests on.
- **Referenced in spec** — the specification sections that link to this decision.
- **Dependent decisions** — the decisions that would have to be revisited if this one changed.

Decisions are in numeric order. Every decision has a heading, so every `D#` link from the specification and from the other artifacts resolves (F45).

## Decisions

### D1: Tables are built once and never mutated

- **Outcome:** All content and configuration is supplied at construction. There is no method to append a row after the fact. The observable form of this is a render-stability guarantee: the same table rendered twice produces identical output, and rendering at one width then another gives the same results as the reverse order.
- **Rationale:** These objects are lazy — rendering happens later and may happen more than once. A mutable table could produce different output on a second render, which is a defect that would be invisible until it bit someone. Review pointed out that immutability at the construction surface is a type-level claim rather than an observable one, so the observable form is stated as behavior (F22).
- **Evidence:** All 15 concrete lazily-formatted constructs in `yuio/string.py` are constructor-only (the concrete subclasses of `_StrBase`: `Format`, `Repr`, `TypeRepr`, `JoinStr`, `JoinRepr`, `Stack`, `Link`, `Indent`, `Md`, `Rst`, `Hl`, `Wrap`, `WithBaseColor`, `Hr`, `Plural`). Trust class: codebase, re-verified at synthesis. (Recount corrected from 14 during review — F21.)
- **Rejected alternatives:** A mutable builder with `add_row`, as `rich` uses. Rejected because it breaks the render-twice guarantee that every sibling construct upholds; the caller can build a list in a loop and pass it, which costs one line. A middle form fixing columns at construction while allowing rows to accumulate was also considered and rejected for the same reason.
- **Driven by findings:** F18, F21, F22
- **Linked technical notes:** —
- **Referenced in spec:** Outcome, Alternate flows and states
- **Dependent decisions:** D2, D26, D33

### D2: The grid holds content only, and the two axes are described separately

- **Outcome:** The grid is a plain sequence of sequences of content. Per-row and per-column configuration lives in two separate parallel sequences of row and column descriptions.
- **Rationale:** The maintainer raised two objections to embedding rulers as marker objects inside the grid. First, typing: a grid holding either content rows or markers forces every caller iterating a table to test which one they have, in a library that type-checks under strict settings. Second, it makes nonsense states representable — two consecutive rulers with no row between them has no meaning. Parallel descriptions make each row own at most one ruler, so the nonsense state cannot be written. Column descriptions already worked this way, so this makes the two axes symmetric.
- **Evidence:** Maintainer's direction during the interview. Trust class: provided. Strict type checking is configured in `tox.toml` (`type-pyright`, `type-ty`, `type-pyrefly`, lines 42–56). Trust class: codebase, re-verified at synthesis.
- **Rejected alternatives:** Ruler markers interleaved in the grid, which reads like the output looks and needs no index arithmetic — rejected on the typing and nonsense-state grounds above. Supporting both was rejected because two mechanisms addressing the same edge can contradict each other with no principled winner.
- **Driven by findings:** —
- **Linked technical notes:** —
- **Referenced in spec:** Primary flow
- **Dependent decisions:** D3, D8, D9, D12, D20

### D3: Headings are an authoring convenience, not a structural concept

- **Outcome:** There is no heading concept in the data model. Naming the columns prepends one content row plus one row description carrying the heading color and a ruler. Several heading rows, a heading column, or no heading at all are all written as ordinary rows and columns.
- **Rationale:** The maintainer's framing: a heading *is* a color and a ruler, both of which the model already expresses. Anything that pins headings structurally then has to grow special cases for the second heading row and the left-hand heading column, neither of which a pinned form can express at all. Because the sugar prepends a row description alongside the row, caller-supplied row descriptions stay matched to the rows the caller wrote — two reviewers independently expected an off-by-one here and there is none, so the specification now says so (F9).
- **Evidence:** Maintainer's direction during the interview. Trust class: provided.
- **Rejected alternatives:** Heading text carried on the column description — rejected because it cannot express stacked heading rows or a heading column. Counts of leading heading rows and columns — rejected as unnecessary once headings reduce to color plus ruler. Marking heading-ness on the row and column descriptions — rejected as verbose for the common case and as permitting non-contiguous headings, which is meaningless.
- **Driven by findings:** F9, F31
- **Linked technical notes:** —
- **Referenced in spec:** Terms, Alternate flows and states
- **Dependent decisions:** D4, D12, D21

### D4: No special minimum width for heading text

- **Outcome:** Heading cells are measured exactly like content cells. There is no rule flooring a column at its heading's full width.
- **Rationale:** Initially specified as a floor, then withdrawn when the maintainer challenged it. A column is never allocated below the width at which its content wraps without breaking a word across lines, and most headings are one word — so a single-word heading already cannot wrap, without any special rule. The floor changes behavior only for multi-word headings, and that case is a "do not wrap this label" preference, which the existing no-wrap control expresses. (The original rationale said "no column shrinks below its longest unbreakable word". Review refuted that mechanism — the library's wrapping breaks long words by default — and [T3](feature-technical-notes.md#t3-what-keeps-a-single-word-heading-from-wrapping) now carries the mechanism that actually holds. The conclusion is unchanged; the rationale wording is corrected here — F7, F37.)
- **Evidence:** Maintainer's challenge during the interview. Trust class: provided. `RR` records the heading floor as the practice of `column(1)` and libsmartcols (A49, A51 — trust class: web, two independent implementations). The redundancy argument rests on the narrowest-form definition in [T1](feature-technical-notes.md#t1-column-width-selection), which is this project's own operational definition rather than a surveyed one; `RR` corroborates a longest-token minimum in rich and pandoc (A26, A48 — trust class: web, two implementations) and CSS's min-content definition (A6). (The earlier citation to "ten implementations and three specifications" was the corroboration count for the *maximum* measurement rule, not the minimum, and has been corrected — F38.)
- **Rejected alternatives:** Flooring every column at its heading width — rejected as redundant for the common case and as a policy dressed up as a structural rule.
- **Driven by findings:** F7, F37
- **Linked technical notes:** [T3](feature-technical-notes.md#t3-what-keeps-a-single-word-heading-from-wrapping)
- **Referenced in spec:** Edge cases and failure modes
- **Dependent decisions:** —

### D5: Alignment choices, and what inference means

- **Outcome:** A column aligns left, right, centered, on the decimal point, or inferred. **The default is left** (F49). Inference is decided once per column: if every cell that counts renders as a number the column aligns on the decimal point, otherwise it aligns left. Which cells count is [D21](#d21-inference-ignores-heading-colored-and-empty-cells).
- **Rationale:** The maintainer asked for both inferred and decimal-point alignment beyond the usual three. Deciding inference per column rather than per cell keeps a column uniform; deciding per cell produces visibly ragged columns exactly when the data is messy, which is when alignment matters most.
- **Evidence:** Maintainer's direction during the interview. Trust class: provided. Width-aware alignment and fill already exist in the codebase (`yuio/string.py`, the `%`-formatting path reachable through `ColorizedString.percent_format`; `RR` A58, V7), so the mechanic is available. Trust class: codebase.
- **Rejected alternatives:** Per-cell inference — rejected for raggedness. Treating inferred as a synonym for left — rejected as making the name meaningless.
- **Open dependency:** what "renders as a number" means is not defined, and decimal alignment needs more width than the column's longest line because the integer and fractional parts are measured separately (F8). Carried as Open item 4 in the spec; the two alignments that depend on it cannot be implemented until it is answered.
- **Driven by findings:** F1, F8, F43
- **Linked technical notes:** —
- **Referenced in spec:** Primary flow, Edge cases and failure modes
- **Dependent decisions:** D21

### D6: Border appearance is described by line weights, not by glyphs

- **Outcome:** Callers and themes declare a line weight per edge. The renderer works out which edges meet at each junction and selects the matching character. No caller or theme author writes a junction character.
- **Rationale:** A rule is one-dimensional, so naming its start, middle, and end is sufficient — which is why the existing horizontal-rule vocabulary works. A table is two-dimensional and junctions are the whole problem; a slot vocabulary has no notion of a junction, so somebody has to keep eleven or more characters mutually consistent by hand. The existing repertoire already contains one character that is wrong, which is direct evidence of how hand-authoring goes.
- **Evidence:** Maintainer's direction during the interview (trust class: provided). The wrong character and the complete 162-entry repertoire are recorded in `RR` (A72, V5) and were verified directly. Trust class: codebase.
- **Rejected alternatives:** A slot vocabulary mirroring the existing horizontal-rule decorations — trivially customizable and able to express non-line-drawing borders, but rejected because junctions cannot be derived from it and consistency becomes the author's problem. A derived default with per-junction overrides as an escape hatch — rejected as two mechanisms for one job, where the override path reintroduces exactly the inconsistency the derivation prevents.
- **Open dependency:** the capability to select a character from a set of line weights is not currently reachable from the theme. `RR` (V5) records that it existed and was *deliberately removed* a month after it landed, so restoring it re-opens a decision rather than filling a gap. Carried as Open item 2 in the spec; the specification's earlier wording ("deferred during a refactor rather than rejected") contradicted the research and has been corrected (F40).
- **Driven by findings:** F20, F40
- **Linked technical notes:** [T2](feature-technical-notes.md#t2-junction-appearance-is-derived-not-authored)
- **Referenced in spec:** Alternate flows and states, Open items
- **Dependent decisions:** D7, D8

### D7: Border appearance comes from the theme, with a per-table override

- **Outcome:** The theme sets default border weights and colors so every table in an application matches. A single table may override the border for one construction, including turning it off entirely. Character choices, including which strong family is used and the plain-character substitutes, remain the theme's.
- **Rationale:** Every other decoration in the library already works this way — parallel line-drawing and plain-character maps selected by what the output stream can display. Putting borders anywhere else would give the plain-character fallback no natural home. The override is per construction, not per render: everything about a table is fixed when it is built ([D1](#d1-tables-are-built-once-and-never-mutated)), so "for one render" was a contradiction and has been corrected (F17, F36).
- **Evidence:** Maintainer's direction during the interview (trust class: provided). The existing decoration mechanism with its capability-based selection is in `yuio/theme.py` (`msg_decorations_unicode` / ASCII pairs, `get_msg_decoration`). Trust class: codebase.
- **Rejected alternatives:** Theme-only, which gives the strongest consistency but leaves a caller unable to draw one borderless table without switching themes. Constructor-only, which is simplest but re-specifies style at every call site and strands the fallback.
- **Open dependency:** the theme defines no color path for tables today — a search of `yuio/theme.py` finds color paths for messages, tasks, highlighting, tracebacks, logs and widgets, and none for table headings, cells, rulers or borders (trust class: codebase). Carried as Open item 3 in the spec.
- **Driven by findings:** F4, F17, F36
- **Linked technical notes:** —
- **Referenced in spec:** Actors and triggers, Primary flow, Coordinations
- **Dependent decisions:** D24

### D8: Rulers are set per row and per column, not per cell

- **Outcome:** Each row and each column may declare the weight of the ruler after it, including absent, which is how two columns are made to read as one group. Individual cells cannot override borders.
- **Rationale:** Per-row and per-column rulers are exactly "assign a weight to each grid line", which the derived-junction approach handles with no extra machinery, since every junction reads the four edges meeting at it. Per-cell borders break that: a cell's edge is shared with its neighbor, the two can disagree, and there is no principled winner. The chosen boundary is where the model stays coherent.
- **Evidence:** Maintainer's direction during the interview. Trust class: provided. The shared-edge conflict is a property of the model in [T2](feature-technical-notes.md#t2-junction-appearance-is-derived-not-authored), not an external claim. (The earlier evidence line asserted that `RR` records no surveyed terminal library offering per-cell borders. That citation does not resolve — `RR` surveys layout algorithms and records nothing about border-control granularity — and has been withdrawn. The decision stands on the shared-edge argument and the absence of a described need; the withdrawn citation was corroborating, not load-bearing — F38.)
- **Rejected alternatives:** Whole-table borders only — rejected because it cannot suppress a single ruler to group two columns visually, which the maintainer wanted. Per-cell overrides — rejected on the shared-edge conflict above.
- **Driven by findings:** F38
- **Linked technical notes:** [T2](feature-technical-notes.md#t2-junction-appearance-is-derived-not-authored)
- **Referenced in spec:** Alternate flows and states
- **Dependent decisions:** D9

### D9: A ruler belongs to the item before it

- **Outcome:** A row's ruler is the horizontal line below it; a column's ruler is the vertical line to its right. The outer border is configured separately. The last row's and last column's ruler would fall outside the table and is ignored.
- **Rationale:** With rulers carried on parallel descriptions ([D2](#d2-the-grid-holds-content-only-and-the-two-axes-are-described-separately)) each row owns at most one ruler, so the ruler has to be anchored to one side of its item. Anchoring to the item *after* would mean that styling the line under a heading requires reaching for the following row, which is the common case done backwards.
- **Evidence:** Follows from [D2](#d2-the-grid-holds-content-only-and-the-two-axes-are-described-separately), whose parallel-description shape is the maintainer's direction. Trust class: provided. The consequence for the last row was surfaced in review as a trap for the advertised totals-row path (F10), and the spec now states where the divider goes.
- **Rejected alternatives:** Anchoring rulers to the item after — rejected on the heading case above. Raising when a ruler is declared on the last item — rejected under [D30](#d30-no-input-causes-a-failure).
- **Driven by findings:** F10
- **Linked technical notes:** —
- **Referenced in spec:** Alternate flows and states
- **Dependent decisions:** —

### D10: When nothing fits, clip rather than overflow, refuse, or restructure

- **Outcome:** Where content cannot fit the width available, cells are clipped and marked with the theme's overflow indicator. The table stays rectangular and within its width. Clipping is applied per cell in every table ([D28](#d28-clipping-is-a-per-cell-guarantee-not-a-fallback-mode)), and chrome is shed before content is clipped ([D23](#d23-below-the-structural-minimum-chrome-is-shed-in-a-stated-order)).
- **Rationale:** The alternatives each fail in a worse way. Overflowing means the terminal re-wraps the lines and the box drawing is destroyed — the borders stop lining up, which is worse than losing a few characters. Refusing silently discards the caller's data. Restructuring into a stacked layout produces the most useful output but is a second renderer to specify and test.
- **Evidence:** Maintainer's direction during the interview (trust class: provided). `RR` records lipgloss truncating with an ellipsis where wrapping is off (A42) and cli-table3 carrying SGR-preserving truncation (A45) — trust class: web, two independent implementations. It records overflow as the failure mode that actually reaches users in comfy-table's own defect history (A35 — trust class: web, single-source, and `RR` V9 narrows it to that project alone). It also records that yuio's own convention elsewhere is to refuse rather than overflow (`parse._CodeRenderer` returns empty below width 10; the CLI help formatter switches layout below width 50 — A63, A68, V6), which this decision knowingly departs from. (The earlier evidence line cited "lipgloss and tabled" as corroborating clipping; `RR` records tabled as decrementing widths and then wrapping, not truncating, so the second citation has been replaced with the one that resolves — F39.)
- **Rejected alternatives:** Overflow past the requested width, which is the HTML answer and is lossless — rejected because destroyed borders are worse than elided text for this medium. Refusing below a threshold, which matches the existing convention above — rejected as hostile. Degrading to a stacked layout, which matches how the command-line help formatter narrows — rejected as a second renderer, and recorded as the natural extension if clipping proves insufficient.
- **Driven by findings:** F3, F5, F39
- **Linked technical notes:** [T1](feature-technical-notes.md#t1-column-width-selection)
- **Referenced in spec:** Primary flow, Edge cases and failure modes
- **Dependent decisions:** D23, D28, D31

### D11: Spanning cells are deferred

- **Outcome:** No cell may span several columns or rows in this version.
- **Rationale:** No described need. The grouped-heading case that usually motivates spans is expressible by repeating the group label across the columns it covers. The researched rule for folding a spanning cell's width demand back onto its columns is the least-evidenced part of the whole report.
- **Evidence:** `RR` names the span rule as resting on one unreplicated implementation (A44) plus an obsolete specification draft (A4), and names it the first thing to cut. Trust class: web, single-source, explicitly flagged by `RR` V9. `RR` also records that neither `rich` nor comfy-table supports spans at all, the latter listing it among features that will most likely not be added (A31, A32, A36). Trust class: web, corroborated.
- **Rejected alternatives:** Column spans only in this version, which covers grouped headings and is well-defined on one axis. Both axes, which the cited implementation gets for nearly the same cost through one generic path. Both rejected for want of a described need.
- **Driven by findings:** —
- **Linked technical notes:** —
- **Referenced in spec:** Out of scope, Deferred (YAGNI)
- **Dependent decisions:** —

### D12: Both rows and columns may carry a color

- **Outcome:** Row descriptions and column descriptions each carry an optional color applied beneath every cell on that axis.
- **Rationale:** Per-column color was deferred in the first round as unevidenced. Reducing headings to "a color and a ruler" then supplied the evidence directly: a left-hand heading column *is* a column carrying the heading color, and without it that case can only be written by tagging every cell by hand, which scales with row count. Row color has an independent forcing function rather than resting on symmetry: [D3](#d3-headings-are-an-authoring-convenience-not-a-structural-concept) makes naming the columns prepend a row description *carrying the heading color*, so the heading sugar does not work without it. (Rationale corrected during review — the log originally cited symmetry, which is a YAGNI anti-pattern this spec's own bar would have cut, taking the heading sugar with it. F27.)
- **Evidence:** Maintainer's direction during the interview. Trust class: provided. The forcing function is [D3](#d3-headings-are-an-authoring-convenience-not-a-structural-concept), which is itself provided.
- **Rejected alternatives:** Neither axis, leaving callers to tag cell content directly, which is already possible and adds no surface — rejected because it makes a heading column scale badly. Columns only — rejected because the heading sugar in D3 needs row color to exist.
- **Driven by findings:** F13, F27
- **Linked technical notes:** —
- **Referenced in spec:** Primary flow
- **Dependent decisions:** D29

### D13: Padding is one table-wide value, defaulting to a single space

- **Outcome:** One padding value applies inside every cell on both sides. It is not per column and not asymmetric.
- **Rationale:** Every case described in the interview is satisfied by a single value, and padding is the largest single chrome cost because it is multiplied by column count.
- **Evidence:** No described need for per-column or asymmetric padding — YAGNI simpler-version gate; trust class: provided. The default of one space on each side is what the chrome arithmetic reviewers derived assumes (roughly three cells per column plus one: two padding cells plus one ruler — F3), and that arithmetic is what [D23](#d23-below-the-structural-minimum-chrome-is-shed-in-a-stated-order) rests on. The choice of *one* rather than another small number carries no external citation and is a reversible default.
- **Rejected alternatives:** Per-column padding and independent left/right values — rejected as unevidenced surface; both remain reachable later and are recorded in the spec's Deferred table with a reopening trigger.
- **Open dependency:** no bound on the padding value is stated. A large value degrades through [D23](#d23-below-the-structural-minimum-chrome-is-shed-in-a-stated-order) and cannot raise under [D30](#d30-no-input-causes-a-failure), so the behavior is defined; what is unstated is whether out-of-range values are bounded at all (F23). Carried as Open item 6.
- **Driven by findings:** F23, F43
- **Linked technical notes:** [T1](feature-technical-notes.md#t1-column-width-selection)
- **Referenced in spec:** Primary flow, Open items
- **Dependent decisions:** D22

### D14: Cells sit at the top of a tall row

- **Outcome:** A row is as tall as its tallest cell; shorter cells pad below. This is not configurable in this version.
- **Rationale:** A row's height falls out of its tallest cell, and vertical placement of the shorter ones is a preference nobody described.
- **Evidence:** No described need for configurability — YAGNI evidence gate; trust class: provided. `RR` records vertical alignment as a separate per-cell setting in two surveyed libraries (A37, A39 — trust class: web, two implementations), so the extension point is known; row and column descriptions already exist, so adding it later is one field. Nothing in the survey establishes a *default*, so top rests on no external citation; it is the cheapest default and reversible under the trigger recorded in the spec's Deferred table.
- **Rejected alternatives:** Making it configurable per row and per column now — deferred as unevidenced.
- **Driven by findings:** —
- **Linked technical notes:** —
- **Referenced in spec:** Primary flow
- **Dependent decisions:** —

### D15: Width comes from the render context, with a construction-time override

- **Outcome:** A table renders into the width of whatever it is printing into, and accepts an explicit width for one render. Where output is not a terminal, the theme's fallback width applies.
- **Rationale:** This is how every other width-sensitive construct in the library already behaves, so a table needs no new concept and inherits the non-terminal case for free.
- **Evidence:** `yuio/string.py` width-sensitive constructs take a per-call `width` override (`Hr`, `Wrap`) and otherwise read the width from the render context; the non-terminal fallback is `Theme.fallback_width`, a documented, themeable, config-loadable attribute defaulting to 80 (`yuio/theme.py:814`). Trust class: codebase, re-verified at synthesis. `RR` V6 records the same and corrects an earlier characterisation of the fallback as a fixed constant.
- **Rejected alternatives:** Fixing the width at construction — rejected because it defeats the point of a lazily-formatted construct, which is that the same object prints correctly into whatever it lands in.
- **Driven by findings:** —
- **Linked technical notes:** —
- **Referenced in spec:** Primary flow, Alternate flows and states
- **Dependent decisions:** D22

### D16: Ragged rows are padded, not rejected

- **Outcome:** The table has as many columns as the longest row; short rows gain empty cells. Extra row or column *descriptions* beyond the number of rows or columns are ignored, and do not widen or lengthen the table.
- **Rationale:** An error helps nobody printing heterogeneous data, and raising would contradict [D30](#d30-no-input-causes-a-failure). The asymmetry with column names — which do form a row, and so do widen the table — is derivable from [D3](#d3-headings-are-an-authoring-convenience-not-a-structural-concept) but was stated nowhere, and two adjacent authoring surfaces behaving oppositely for the same shape of mistake is worth stating (F31).
- **Evidence:** No described need for rejection; trust class: provided. (An earlier evidence line asserted that every surveyed library pads. `RR` records nothing about ragged-row handling, so that citation does not resolve and has been withdrawn — F38. What remains is the consistency argument with [D30](#d30-no-input-causes-a-failure) and the absence of a described need.)
- **Rejected alternatives:** Raising on a ragged grid — rejected as unhelpful for heterogeneous data and inconsistent with the no-failure rule. Truncating to the shortest row — rejected as silently discarding data.
- **Driven by findings:** F31, F38
- **Linked technical notes:** —
- **Referenced in spec:** Alternate flows and states, Edge cases and failure modes
- **Dependent decisions:** D21

### D17: An empty table emits nothing

- **Outcome:** A grid with no rows, with no columns, or with only empty rows emits nothing to the output stream at all — not a blank line, and no empty frame. Naming the columns makes the grid non-empty, because the names form a row; that heading row renders.
- **Rationale:** An empty frame is noise. Stating the outcome at the output surface rather than as "renders nothing" is what makes it assertable: review found that the repository's golden serialiser joins rendered lines with newlines, so zero lines and one empty line serialise identically and a golden test would pass under either behavior (F16).
- **Evidence:** Review of the repository's golden-file serialisation, with two existing golden files demonstrating the collision. Trust class: codebase. The named-columns case is forced by [D3](#d3-headings-are-an-authoring-convenience-not-a-structural-concept) — trust class: provided.
- **Rejected alternatives:** Rendering an empty frame — rejected as noise. "Renders nothing" as the wording, with headings suppressed too — rejected because it was not assertable and because suppressing a named heading row directly contradicts D3.
- **Driven by findings:** F16
- **Linked technical notes:** —
- **Referenced in spec:** Edge cases and failure modes
- **Dependent decisions:** —

### D18: Tables are reachable from the main output surface

- **Outcome:** A table is reachable under the same name from both the string-building surface and the main output surface.
- **Rationale:** Every other lazily-formatted construct is reachable both ways, and a caller who has to import a second module to print a table will notice the seam.
- **Evidence:** `yuio/io.py` mirrors the string-building constructs under the same names — `md`, `rst`, `hl`, `hr` are in its `__all__` and correspond to `yuio.string.Md`, `Rst`, `Hl`, `Hr`. Trust class: codebase, re-verified at synthesis.
- **Rejected alternatives:** String-building surface only — rejected as a seam every caller would hit. (Scope correction from review: the claim that a table is accepted anywhere lazily-formatted content is accepted is untrue for single-line surfaces such as prompts and status lines, which are now out of scope — F33.)
- **Driven by findings:** F33
- **Linked technical notes:** —
- **Referenced in spec:** Coordinations
- **Dependent decisions:** —

### D19: Documentation integration is a later phase

- **Outcome:** Neither document reader learns table syntax, and the document renderer gains no table element.
- **Rationale:** Direct instruction from the maintainer, scoping this version to the standalone construct.
- **Evidence:** Maintainer's direction. Trust class: provided. Both readers currently document tables as unsupported and silently absorb table syntax into a paragraph, so nothing regresses (`RR` A62). Trust class: codebase.
- **Rejected alternatives:** Shipping the reader and renderer integration together, which would let existing documents gain tables immediately — rejected as explicitly out of scope for this phase.
- **Driven by findings:** —
- **Linked technical notes:** —
- **Referenced in spec:** Out of scope
- **Dependent decisions:** —

### D20: The grid argument is named for its contents, and the two axis arguments for their axes

- **Outcome:** The three construction arguments are named for the grid of content and for the two axes that describe it.
- **Rationale:** The two description sequences carry the same fields on different axes, so naming one for its axis and the other for its role would read asymmetrically at every call site.
- **Evidence:** Naming consistency with [D2](#d2-the-grid-holds-content-only-and-the-two-axes-are-described-separately), which is the maintainer's direction. Trust class: provided. Symmetry here is an argument about *naming* two things that already exist on independent evidence ([D2](#d2-the-grid-holds-content-only-and-the-two-axes-are-described-separately), [D12](#d12-both-rows-and-columns-may-carry-a-color)); it is not a justification for building surface, which is the form the YAGNI rule rejects and which was cut once already (F27).
- **Rejected alternatives:** Keeping the conventional name for the data and qualifying the row descriptions instead — rejected because the two axes would then be named asymmetrically while carrying the same fields.
- **Driven by findings:** —
- **Linked technical notes:** —
- **Referenced in spec:** — (naming only; the spec uses the resulting vocabulary — grid, column descriptions, row descriptions — throughout Primary flow)
- **Dependent decisions:** —

### D21: Inference ignores heading-colored and empty cells

- **Outcome:** A column aligns on the decimal point when every cell that counts renders as a number. Cells carrying the heading color, and empty cells inserted to pad short rows, do not count.
- **Rationale:** Review found a collision between two settled decisions. [D3](#d3-headings-are-an-authoring-convenience-not-a-structural-concept) makes a heading an ordinary row, so a heading like "Qty" is a cell in its column; [D5](#d5-alignment-choices-and-what-inference-means) requires every cell to be numeric. Together, inference falls back to left on every named table — the common case — and the feature is inert exactly where it is wanted. The same mechanism fires on ragged grids, where padding cells silently re-align a column ([D16](#d16-ragged-rows-are-padded-not-rejected)). Keying the exclusion on the heading color uses the marker already in the model rather than reintroducing a structural heading.
- **Evidence:** Maintainer's decision after review. Trust class: provided. The collision was found independently by two reviewers (F1).
- **Rejected alternatives:** Dropping inference and shipping explicit alignments only — clean, and reviewers judged inference's evidence thin, but the maintainer asked for it explicitly. Ignoring any unparseable cell, which is most forgiving but leaves "contradicts" undefined and would right-align a mostly-textual column.
- **Trade-off accepted:** layout now reads a styling property, which is a mild coupling.
- **Open dependency:** shares Open item 4 with [D5](#d5-alignment-choices-and-what-inference-means) — what counts as a number is undefined (F8).
- **Driven by findings:** F1, F8
- **Linked technical notes:** —
- **Referenced in spec:** Edge cases and failure modes, Open items
- **Dependent decisions:** —

### D22: A stated column width measures content cells only

- **Outcome:** Padding and rulers are added around a stated width. A width of ten means ten cells of text regardless of padding or border settings. Chrome is subtracted from the available width before any column competes for what remains.
- **Rationale:** Review found that the spec never said what "remaining width" remained after, so the headline promise held only by accident. A content-only unit means the number a caller states keeps its meaning when padding or borders change, which is what a caller setting a width is reasoning about.
- **Evidence:** Maintainer's decision after review. Trust class: provided. The gap was found by all three reviewers independently (F2). `RR` records the same ordering in the most explicitly documented surveyed allocator, which subtracts borders, padding and fixed columns from the budget before distributing (A33) — trust class: web, single-source, corroborating only.
- **Rejected alternatives:** Content plus padding, matching the default web box model — rejected because the same number yields different text capacity as padding changes. Total cells occupied including the ruler — easiest for hitting a total-width target, rejected as least predictable for text capacity.
- **Driven by findings:** F2
- **Linked technical notes:** [T1](feature-technical-notes.md#t1-column-width-selection)
- **Referenced in spec:** Primary flow
- **Dependent decisions:** D23, D31

### D23: Below the structural minimum, chrome is shed in a stated order

- **Outcome:** When chrome alone exceeds the available width, the table sheds column rulers, then the border, then padding — and only then clips content. Every stage stays rectangular and within the width. Row rulers are never shed: a horizontal line consumes no width, so shedding it recovers nothing against a width shortfall ([D36](#d36-the-degradation-ladder-starts-at-column-rulers), F52).
- **Rationale:** Chrome costs roughly three cells per column plus one. At the default fallback width of 80, a twenty-column table leaves under one cell of content per column, and past twenty-seven columns the frame alone exceeds the budget. Reviewers showed the previous spec committed to four things — rectangular, within width, no column dropped, content clipped not omitted — that are jointly unsatisfiable there. This was flagged in the background research and dropped when the spec was written: the research asked for both a policy and a minimum viable width, and only the policy was recorded. Shedding preserves the most information at each step and keeps the invariant true throughout.
- **Evidence:** Maintainer's decision after review. Trust class: provided. The arithmetic and the unsatisfiability were derived independently by two reviewers, and the case is reachable in this repository — the default test context width is 20 (`test/conftest.py:85`, trust class: codebase, re-verified at synthesis). The fallback width is themeable and defaults to 80 (`yuio/theme.py:814`). The omission against the research is recorded in `RR` (Recommendation, "Case 1 needs a decision, not a default"; V6).
- **Rejected alternatives:** Refusing below a floor, which matches the existing convention in `parse._CodeRenderer` and the CLI help formatter (`RR` A63, A68) — rejected as silently discarding data. Keeping the frame inviolable and clipping content to nothing, which preserves border alignment at the cost of output carrying no information.
- **Driven by findings:** F3
- **Linked technical notes:** [T1](feature-technical-notes.md#t1-column-width-selection)
- **Referenced in spec:** Outcome, Edge cases and failure modes
- **Dependent decisions:** —

### D24: The default appearance is a full grid

- **Outcome:** A table with no configuration draws an outer border, a ruler between every pair of columns, and a ruler between every pair of rows.
- **Rationale:** Review found the commonest call's output was never described — a reader finished the spec unable to picture it, and an implementer would have picked a default nobody reviewed. A full grid makes every cell boundary unambiguous, which suits a feature whose stated purpose is drawing tables, The cheaper looks are reachable by setting the border and the per-column and per-row rulers, not by a single argument — an earlier draft of this rationale claimed otherwise and was struck (F48).
- **Evidence:** Maintainer's decision after review. Trust class: provided. The gap was raised twice by one reviewer and corroborated by a second (F4).
- **Rejected alternatives:** Padding-only separation, matching command-line help output — cheapest in width and best inside indented content, rejected as sitting oddly with a table-drawing feature. Outer border with column rulers but no row rulers, the classic compact form — rejected in favor of unambiguous boundaries.
- **Trade-off accepted:** a full grid roughly doubles a table's height and is the most expensive default in width, which reaches the degradation ladder sooner.
- **Driven by findings:** F4
- **Linked technical notes:** —
- **Referenced in spec:** Alternate flows and states
- **Dependent decisions:** D23

### D25: Table rulers are separate vocabulary from the existing horizontal rule

- **Outcome:** The standalone rule the library already draws keeps its weights numbered zero through two. Table rulers and borders use absent, light, and strong. The two are not reconciled.
- **Rationale:** The strong family maps to a character repertoire the numbered scale does not model, and unifying them would change existing behavior for a naming benefit.
- **Evidence:** `yuio/string.py`, `Hr` documents `weight` as `0` no ruler, `1` normal, `2` bold, with further styles addable by name through the theme's message decorations. Trust class: codebase, re-verified at synthesis. The collision was raised in review (F19), which also notes that "heading" already names an unrelated function on the output surface (`yuio.io.heading`) — trust class: codebase.
- **Rejected alternatives:** Unifying the two vocabularies — rejected as changing existing behavior for a naming benefit. Renaming the table concept to avoid the collision — rejected because "ruler" is the accurate word for the thing; the collision is recorded as an open item instead so it stays visible to callers.
- **Driven by findings:** F19
- **Linked technical notes:** —
- **Referenced in spec:** Terms, Open items
- **Dependent decisions:** —

### D26: The grid is captured at construction

- **Outcome:** A caller mutating the sequence they passed after construction does not change what renders.
- **Rationale:** Without this, immutability is enforced at the surface and defeated through the caller's own reference, and a self-referential cell becomes reachable — the one path to unbounded recursion in an otherwise finite layout.
- **Evidence:** Review (F18). Trust class: provided. The nearest codebase precedent is weaker rather than absent: the join constructs store the caller's iterable and materialise it once on first render through a cached property (`yuio/string.py`, `_JoinBase._collection`), which keeps output stable *across* renders but not between construction and first render. Trust class: codebase, verified at synthesis. This decision takes the stronger point so the render-twice guarantee in [D1](#d1-tables-are-built-once-and-never-mutated) does not depend on when the first render happens.
- **Rejected alternatives:** Materialising at first render, matching the join constructs — rejected because the first render can then differ from what the caller described. Documenting "do not mutate" without capturing — rejected as an unenforced rule protecting the feature's own guarantee.
- **Driven by findings:** F18
- **Linked technical notes:** —
- **Referenced in spec:** Primary flow
- **Dependent decisions:** —

### D27: Cells are rendered at a width, not wrapped afterwards

- **Outcome:** Every cell is given its column's content width and renders into it. Cells are not rendered first and re-wrapped after.
- **Rationale:** Review found the previous wording — every cell "wrapped to its column's final width" — destroys any content that lays itself out. A rendered table is a block of fixed-width lines whose borders sit at fixed offsets; re-wrapping folds those lines and ruins it. The same applies to formatted text and highlighted code. The distinction already exists in the codebase: the wrapping construct renders its inner content *at* a reduced width and marks the result, rather than wrapping afterwards.
- **Evidence:** `yuio.string.Wrap` demonstrates the pattern (`RR` A60). Trust class: codebase.
- **Rejected alternatives:** Render-then-wrap, which is simpler and works for plain text only.
- **Driven by findings:** F6
- **Linked technical notes:** [T4](feature-technical-notes.md#t4-width-sensitive-content-must-be-given-its-width)
- **Referenced in spec:** Primary flow, Edge cases and failure modes
- **Dependent decisions:** D28

### D28: Clipping is a per-cell guarantee, not a fallback mode

- **Outcome:** Any cell wider than its column is clipped to exactly the column width and marked, in every table at every width — not only when the budget cannot fit the narrowest form of every column. No cell is ever broken across lines mid-word to make it fit; where the width forces the issue, the cell is clipped and marked instead.
- **Rationale:** Content that lays itself out is returned intact when it exceeds the width it was given. Highlighted snippets, formatted text, links, rules and both document renderers all produce such content. Under the previous global-trigger wording, a cell holding a highlighted snippet would overflow its column *in a table that fits comfortably*, shifting every border to its right. A global trigger cannot protect the invariant because the violation is local.
- **Evidence:** Reviewer executed the wrapping primitive to confirm: a nineteen-cell no-break block asked to fit five comes back nineteen wide. Trust class: codebase — re-verified at synthesis (`ColorizedString` carrying a no-wrap region, `wrap(5)`, returns one line of width 19, because `break_long_nowrap_words` is `False` by default). The companion default, `break_long_words=True`, is why the no-mid-word-break clause is a table-level choice rather than the wrapper's default behavior (F35).
- **Rejected alternatives:** Keeping clipping as a mode entered when space runs out — rejected because it leaves the common case unprotected. Letting the wrapper break long words inside cells, which is its default — rejected because a word split across lines inside a bordered cell reads as corruption rather than as intentional degradation, and because [T3](feature-technical-notes.md#t3-what-keeps-a-single-word-heading-from-wrapping)'s account of single-word headings depends on it not happening.
- **Driven by findings:** F5, F35
- **Linked technical notes:** [T4](feature-technical-notes.md#t4-width-sensitive-content-must-be-given-its-width)
- **Referenced in spec:** Primary flow, Coordinations, Edge cases and failure modes
- **Dependent decisions:** —

### D29: Where a row and a column color cross, the row's color wins

- **Outcome:** At an intersection where both a row description and a column description carry a color, the row's color applies.
- **Rationale:** The intersection is cell zero of any table having both a heading row and a heading column, so it is not a corner case — it is exactly the pair [D3](#d3-headings-are-an-authoring-convenience-not-a-structural-concept) and [D12](#d12-both-rows-and-columns-may-carry-a-color) exist to support. Rows win because tables are read along rows. Where both carry the heading color the choice is invisible.
- **Evidence:** Review (F13). Trust class: provided; the reading-order argument carries no external citation and the common case is invisible either way.
- **Rejected alternatives:** Column wins — rejected as against reading order. Content color always wins over both — rejected because it makes a heading column unstyleable without touching every cell, which is the case D12 exists for.
- **Driven by findings:** F13
- **Linked technical notes:** —
- **Referenced in spec:** Alternate flows and states
- **Dependent decisions:** —

### D30: No input causes a failure

- **Outcome:** Every degenerate grid, description set, and width degrades to a rendered result rather than raising.
- **Rationale:** Previously implied by an edge-case table listing ten situations and zero failures. A test author would have had to guess at the total property; stating it makes it assertable.
- **Evidence:** Review (F25). Trust class: provided. Consistent with [D16](#d16-ragged-rows-are-padded-not-rejected) and [D23](#d23-below-the-structural-minimum-chrome-is-shed-in-a-stated-order), which are the two places a raise would otherwise be tempting.
- **Rejected alternatives:** Raising on the degenerate cases that indicate caller error (ragged grids, rulers on the last row, widths below the structural minimum) — rejected because printing is a diagnostic path and a raise there costs more than a degraded table.
- **Driven by findings:** F25
- **Linked technical notes:** —
- **Referenced in spec:** Edge cases and failure modes
- **Dependent decisions:** —

### D31: A stated width is a request the budget overrides

- **Outcome:** Where a stated column width cannot be honored within the available width, the budget wins and the column is clipped. A stated width narrower than the column's content also wins, and the content is clipped. A stated minimum exceeding a stated maximum resolves in favor of the minimum. Where every column states a width and their sum is under the budget, the surplus is left unspent and the table is narrower than its budget.
- **Rationale:** The previous wording demanded both "keeps its stated width" and "within its width" in the one case where they conflict. Treating stated widths as hard guarantees breaks the feature's central invariant, which is the thing the feature exists to keep.
- **Evidence:** Review, three reviewers on the two collisions (F14, F24). Trust class: provided. The termination hole it exposes — every column stated, competing set empty, both stated stopping conditions vacuously true while the total still exceeds the budget — is recorded in [T1](feature-technical-notes.md#t1-column-width-selection), and `RR` records a surveyed implementation with a real over-width exit path of that shape (A24, A35).
- **Rejected alternatives:** Treating stated widths as hard guarantees — rejected because it breaks the central invariant. Raising when a stated width cannot be honored — rejected under [D30](#d30-no-input-causes-a-failure).
- **Driven by findings:** F14, F24
- **Linked technical notes:** [T1](feature-technical-notes.md#t1-column-width-selection)
- **Referenced in spec:** Edge cases and failure modes
- **Dependent decisions:** —

### D32: Alignment assumes content free of escape sequences

- **Outcome:** Alignment is guaranteed for content measured in terminal cells. It is not guaranteed for raw escape sequences embedded in plain strings, or for emoji built from joined sequences.
- **Rationale:** Raw escape sequences are measured at their literal length and render as nothing, so the row falls short and everything to its right shifts; joined emoji are measured wider than they draw. Both are documented limitations of the underlying width measurement, so the previous unqualified claim that alignment holds was an overclaim.
- **Evidence:** Reviewer executed the width primitive to confirm; the grapheme-cluster limitation is documented in its own docstring, and the decision not to bundle a wide-character library is recorded in a source comment (`RR` A56). Trust class: codebase. The escape-sequence case is reachable because the library ships a subprocess module and captured output carries such sequences (F15).
- **Rejected alternatives:** Sanitising cell content — rejected as changing what callers can print. Claiming alignment unconditionally — rejected as asserting an invariant the foundation disclaims.
- **Driven by findings:** F15
- **Linked technical notes:** —
- **Referenced in spec:** Edge cases and failure modes
- **Dependent decisions:** —

### D33: Widths are whole cells and the remainder is deterministic

- **Outcome:** Column widths are whole cells. Surplus that does not divide evenly goes to the leftmost competing columns.
- **Rationale:** Uniform sharing of a budget that does not divide evenly leaves a remainder with no stated recipient. The same table must render identically twice ([D1](#d1-tables-are-built-once-and-never-mutated)), and renderer output in this repository is pinned with golden files, so an unstated recipient is a flaky test waiting to happen.
- **Evidence:** Review (F22). Trust class: provided. The repository pins renderer output with golden files under `test/regression_data/<module>/` (`RR` A74). Trust class: codebase. `RR` further records that the two candidate distribution rules differ *only* in which column absorbs the integer remainder (V3 correction), so this is the one place the choice is observable. The most explicitly documented surveyed allocator gives the remainder to the first columns (A33) — trust class: web, single-source, corroborating only.
- **Rejected alternatives:** Distributing the remainder to the widest or the last columns — rejected as equally arbitrary and less predictable to read. Fractional widths — rejected because output is whole cells.
- **Driven by findings:** F22
- **Linked technical notes:** [T1](feature-technical-notes.md#t1-column-width-selection)
- **Referenced in spec:** Alternate flows and states, Edge cases and failure modes
- **Dependent decisions:** —

## Decision provenance

33 decisions. 14 rest primarily on the maintainer's direction (provided): D2, D3, D4, D5, D6, D7, D8, D10, D12, D19, D21, D22, D23, D24. The remaining 19 rest on existing conventions in the codebase or on review evidence: D1, D9, D11, D13, D14, D15, D16, D17, D18, D20, D25, D26, D27, D28, D29, D30, D31, D32, D33.

Commitments whose evidence is a preference rather than a citation, flagged rather than dressed up: the choice of a single space as the default padding (D13), top rather than bottom or centered vertical placement (D14), and rows rather than columns winning a color collision (D29). All three are one-field reversible and none is load-bearing for the feature's invariant.

### D34: Wide-script wrapping is a wrapper concern, not a table concern

- **Outcome:** The table never breaks a word mid-way, so content with no interior break point floors its column at its full natural width and clips below that. Wide-script text has no break point because the shared word separator recognises whitespace, hyphens and em-dashes only. That is recorded as a limitation of the shared wrapping primitive and is **out of scope for this feature**.
- **Rationale:** Review found that a technical note justified its measurement rule by claiming the rule avoided exactly this outcome, when measurement shows it produces it — a nine-character wide-script string floors at 18 cells and a typical URL at 44. The maintainer's framing resolved it: the table picks a break policy, and the consequences follow from the primitive's behaviour. Writing a wide-script story into the table would duplicate a rule that belongs one layer down, and if the primitive ever gains one, tables improve with no change here.
- **Evidence:** Maintainer's direction. Trust class: provided. The floor measurements and the separator's rule set were verified by execution against `main`. Trust class: codebase.
- **Rejected alternatives:** Adding a wide-script break rule as part of this feature — rejected because the primitive is shared by every other construct, so the change would alter behaviour for callers unrelated to tables, and the specification commits a table to wrapping identically to standalone wrapping. Allowing the table to break words mid-way — rejected because it is what keeps a single-word heading from wrapping and what makes clipping the visible degradation.
- **Driven by findings:** F50
- **Linked technical notes:** [T1](feature-technical-notes.md#t1-column-width-selection), [T3](feature-technical-notes.md#t3-what-keeps-a-single-word-heading-from-wrapping)
- **Referenced in spec:** Edge cases and failure modes
- **Dependent decisions:** D28

### D35: Width-sensitive content is probed at two bounded widths

- **Outcome:** A cell whose content lays itself out is measured by rendering it at two bounded widths — the content budget and the narrowest width worth considering — never at an unbounded or sentinel width. Content that honours its given width yields a genuinely different pair; fully elastic content yields the same value twice, which correctly reports no preference.
- **Rationale:** A technical note asked for the widest form to be "what it renders to when unconstrained". There is no unconstrained width in this library, and probing at a large sentinel is unsafe rather than merely inelegant: measurement showed a single elastic cell materialising a hundred million cells in thirty milliseconds. A rule that measures at infinity also allocates without bound, because such a column's maximum is always "everything available". Two bounded probes give the pair the allocator needs and cannot run away.
- **Evidence:** Verified by execution against `main`; two specialists reached the same correction independently. Trust class: codebase.
- **Rejected alternatives:** A protocol method letting content report its own structural minimum — rejected as a single-implementation interface with no second caller. A single probe at the content budget — rejected because the allocator needs a pair and one probe yields one point.
- **Driven by findings:** F51
- **Linked technical notes:** [T1](feature-technical-notes.md#t1-column-width-selection), [T4](feature-technical-notes.md#t4-width-sensitive-content-must-be-given-its-width)
- **Referenced in spec:** Primary flow
- **Dependent decisions:** D27

### D36: The degradation ladder starts at column rulers

- **Outcome:** When chrome exceeds the available width, the shed order is column rulers, then the outer border, then padding, then content is clipped. Row rulers are not shed, because a horizontal line consumes no width.
- **Rationale:** The ladder's trigger is a width shortfall, and its first rung as previously written recovered zero width — it removed a horizontal line, which frees no cells. It also shed something the specification's own definition of chrome excludes, since that definition is "everything that consumes width". Dropping the rung makes every step of the ladder do work and leaves the definition intact.
- **Evidence:** Maintainer's decision after review. Trust class: provided. The contradiction between the chrome definition and the ladder was raised at review.
- **Rejected alternatives:** Widening the chrome definition to cover row rulers and keeping the rung — rejected because it redefines a term to preserve a step that recovers nothing. Keeping both and declaring the ladder more than width recovery — rejected as requiring a second justification for a step with no measured benefit.
- **Driven by findings:** F52
- **Linked technical notes:** [T1](feature-technical-notes.md#t1-column-width-selection)
- **Referenced in spec:** Terms, Edge cases and failure modes
- **Dependent decisions:** D23
