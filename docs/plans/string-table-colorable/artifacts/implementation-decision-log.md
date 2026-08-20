# Implementation Decision Log: Table rendering for lazily-formatted strings

Companion to [../feature-implementation-plan.md](../feature-implementation-plan.md), which carries the behavioral and implementation statements; this file carries the question, rationale, evidence and rejected alternatives behind each. Round-by-round history lives in [implementation-iteration-history.md](implementation-iteration-history.md).

Decisions here are **implementation** decisions. Specification decisions D1–D36 live in [decision-log.md](decision-log.md) and are inherited, not restated; where an implementation decision rests on one, it cites it as `D<n>` without a hyphen. Implementation decisions are `D-<n>`, with the counter shared across the trivial and full sections.

Claim IDs `C1`–`C35` refer to the claim ledgers in [implementation-iteration-history.md](implementation-iteration-history.md).

## Trivial decisions

- D-17: An empty table renders to an empty `ColorizedString` — zero lines, not one blank line; [D17](decision-log.md#d17-an-empty-table-emits-nothing) binds the table's own rendering only, so passing an empty table to a general output routine does whatever that routine already does with empty content. Settled by the maintainer's answer to OQ-9. — Referenced in plan: Runtime Behavior, Decomposition and Sequencing (WU6), Definition of Done.
- D-18: The overflow indicator comes from the existing `get_msg_decoration("overflow")` key rather than a new theme key — `Wrap` and `Hr` already resolve it that way (`yuio/string.py:3901`, `yuio/string.py:4059`). — Referenced in plan: Architecture and Integration Points.
- D-23: The junction accessor stays private, closing OI-3. [D-9](#d-9-the-theme-surface-is-minimal-and-the-junction-accessor-is-private) already ships it that way; confirming it is what leaves the deleted-public-accessor decision available rather than pre-empting it. Reopens when a second consumer needs junctions. — Referenced in plan: External Interfaces, Open Items.
- D-27: Padding is clamped at zero and has no upper bound, closing OI-6. A negative value clamps rather than raising, per [D30](decision-log.md#d30-no-input-causes-a-failure); a large value is handled by the degradation ladder, and WU1's property test covers the range regardless. — Referenced in plan: Data Model and Persistence, Open Items.
- D-28: The no-wrap marking survives nesting, closing OI-4 by execution rather than by deferral to WU8. Verified against `Stack`, `Indent` and `Wrap`: a ten-cell three-line no-wrap block stays rectangular through each, and `Indent` widens it to twelve rather than folding it. — Referenced in plan: Runtime Behavior, Open Items.
- D-29: OI-7 is discharged as a documentation obligation: the `TableWeight` docstring states that `Hr` numbers its weights separately, and `Hr`'s states that table weights are a distinct vocabulary. [D-21](#d-21-ruler-weight-is-a-string-valued-enum-not-an-integer) makes the distinction visible to the type checkers, so the docstrings explain rather than enforce. — Referenced in plan: Decomposition and Sequencing (WU3, WU8), Open Items.
- D-19: `width=` is a construction-time argument on `Table`, matching `Wrap` and `Hr`; the discrepancy C28 raised against [D15](decision-log.md#d15-width-comes-from-the-render-context-with-a-construction-time-override) is closed by that decision's retitle during the correction pass. — Referenced in plan: Runtime Behavior, External Interfaces.

## Full decisions

### D-1: The committed public API shape

- **Question:** Where is the public API shape recorded, given that it was pinned with the maintainer during the specification interview and passed to specialists verbally, so that four round-one claims cite evidence a reader cannot open?
- **Decision:** Record it here, as an implementation decision. The shape is `Table(cells, *, headers=, rows=, columns=, border=, padding=, width=)`. `cells` is a plain sequence of sequences of printable content. `Row` and `Column` are symmetric parallel description sequences, each carrying a color and the weight of the ruler after it; `Column` additionally carries alignment and width limits. Tables are immutable. `headers=` is sugar that prepends one content row **and** one row description. All three classes are re-exported from `yuio.io` under the same names.
- **Rationale:** A shape that exists only in conversation cannot be reviewed, cannot be cited, and cannot be checked against the decisions that constrain it. Four round-one claims (C8, C24, C27, C28) each cite "the committed API" as evidence, and a reader following those citations finds nothing. Recording it converts four dangling references into resolvable ones and gives the three traps below something to be decided *against*. It is recorded at implementation stage rather than sent back to the specification because the shape is already committed — this is a documentation gap, not an open design question.
- **Evidence:** Maintainer's direction during the specification interview, relayed to specialists in their round-one briefs; trust class: provided. Every element is consistent with a settled specification decision: content-only grid with two parallel axis descriptions ([D2](decision-log.md#d2-the-grid-holds-content-only-and-the-two-axes-are-described-separately)), argument naming ([D20](decision-log.md#d20-the-grid-argument-is-named-for-its-contents-and-the-two-axis-arguments-for-their-axes)), heading sugar ([D3](decision-log.md#d3-headings-are-an-authoring-convenience-not-a-structural-concept)), immutability ([D1](decision-log.md#d1-tables-are-built-once-and-never-mutated)), per-table border override ([D7](decision-log.md#d7-border-appearance-comes-from-the-theme-with-a-per-table-override)), one table-wide padding value ([D13](decision-log.md#d13-padding-is-one-table-wide-value-defaulting-to-a-single-space)), construction-time width ([D15](decision-log.md#d15-width-comes-from-the-render-context-with-a-construction-time-override)), dual reachability ([D18](decision-log.md#d18-tables-are-reachable-from-the-main-output-surface)). Trust class: provided, cross-checked against the codebase-anchored decision log.
- **Rejected alternatives:**
  - Ruler markers interleaved in the grid — rejected at specification stage ([D2](decision-log.md#d2-the-grid-holds-content-only-and-the-two-axes-are-described-separately)) because it forces every caller iterating a table to test which kind of element they hold, in a library that gates on three strict type checkers, and because it makes two consecutive rulers with no row between them representable.
  - A mutable builder with `add_row` — rejected at specification stage ([D1](decision-log.md#d1-tables-are-built-once-and-never-mutated)) because it breaks the render-twice guarantee every sibling construct upholds.
  - Headings as a structural field on `Column` — rejected at specification stage ([D3](decision-log.md#d3-headings-are-an-authoring-convenience-not-a-structural-concept)) because it cannot express stacked heading rows or a heading column.
  - Sending the shape back to the specification stage to be recorded there — rejected because the specification is closed, the shape is not in dispute, and the maintainer chose to continue rather than pause.
- **Specialist owner:** `software-architect`
- **Revisit criterion:** any change to the argument set, or a maintainer decision that the shape was mis-transcribed here.
- **Dissent (if any):** none recorded.
- **Driven by rounds:** R1 (surfaced the gap through C8, C24, C27, C28), R2 (recorded)
- **Dependent decisions:** D-2, D-3, D-4, D-5, D-16, D-19
- **Referenced in plan:** Data Model and Persistence, Specialist Handoffs for Implementation

### D-2: The two axis arguments keep their committed names

- **Question:** `rows=` does not take row data — `cells` is the sequence of rows and `rows=` is the sequence of row *descriptions*. A caller passing their data as `rows=` gets an empty table rather than an error (C27). Rename, validate at runtime, or leave it?
- **Decision:** Keep the committed names. The guard against the mistake is the type system plus a pinned test of the observable outcome; no runtime type validation is added. `rows=` is typed as a sequence of `Row | None`, and a sequence of sequences of content does not satisfy that, so all three configured checkers reject it at the call site. A test pins the runtime outcome — an empty table — so the behavior is deliberate rather than incidental, and the docstring states it.
- **Rationale:** [D20](decision-log.md#d20-the-grid-argument-is-named-for-its-contents-and-the-two-axis-arguments-for-their-axes) settled that the two axis arguments are named for their axes precisely because they carry the same fields, so renaming one and not the other reintroduces the asymmetry that decision exists to avoid. Renaming both moves the problem rather than solving it. Runtime validation is surface with no cited need: this repository gates on `pyright` (strict), `ty` and `pyrefly` (`tox.toml`), so the mistake is caught before it runs for any typed caller, and adding a check for untyped callers is the configuration-knob-nobody-sets shape the YAGNI rule rejects — with the added cost that a raise sits uneasily beside [D30](decision-log.md#d30-no-input-causes-a-failure).
- **Evidence:** C27 (`junior-developer`, evidenced). Three strict type checkers are configured and all must pass; the configuration is in `tox.toml` and is recorded in [.discovery-notes.md](.discovery-notes.md). Trust class: codebase. [D20](decision-log.md#d20-the-grid-argument-is-named-for-its-contents-and-the-two-axis-arguments-for-their-axes) for the naming constraint; trust class: provided.
- **Rejected alternatives:**
  - Renaming `rows=` to `row_specs=` or `row_styles=` — rejected because it breaks the axis symmetry [D20](decision-log.md#d20-the-grid-argument-is-named-for-its-contents-and-the-two-axis-arguments-for-their-axes) established, and because the same trap then simply moves to `columns=`.
  - Raising a `TypeError` at construction when an element is not a `Row` — rejected as unevidenced runtime surface duplicating what three checkers already do, and as sitting uneasily beside [D30](decision-log.md#d30-no-input-causes-a-failure)'s no-failure posture.
  - Accepting row data in `rows=` and treating it as content — rejected because it makes the same argument mean two things and re-creates the mixed-type problem [D2](decision-log.md#d2-the-grid-holds-content-only-and-the-two-axes-are-described-separately) rejected.
- **Specialist owner:** `software-architect`
- **Revisit criterion:** a caller reports an unexplained empty table traced to data passed as `rows=`, or the repository stops gating on type checkers.
- **Dissent (if any):** none recorded. `junior-developer` raised the trap without proposing a resolution.
- **Driven by rounds:** R1, R2
- **Dependent decisions:** —
- **Referenced in plan:** Data Model and Persistence, Decomposition and Sequencing (WU4)

### D-3: A bare string supplied where a row is expected is one cell

- **Question:** `Table(["ab", "cd"])` type-checks and is ambiguous, because `str` is both `Colorable` and — being a sequence of `str` — a `Sequence[Colorable]`. No checker flags it, and [D30](decision-log.md#d30-no-input-causes-a-failure) forbids raising, so the implementation must choose a meaning (C24).
- **Decision:** A `str` supplied where a row is expected is a **single-cell row**. The grid-capture step detects it and wraps it, so `Table(["ab", "cd"])` renders a two-row, one-column table.
- **Rationale:** Only two readings exist and one of them is absurd: a two-character string as two single-character cells is not a table anybody meant to write. The chosen reading is also the one that keeps the ragged-row rule coherent — a one-cell row is exactly what [D16](decision-log.md#d16-ragged-rows-are-padded-not-rejected) pads out — so the degenerate input lands in machinery that already exists rather than needing its own path.
- **Evidence:** C24 (`junior-developer`, evidenced). The type-alias definition is at `yuio/string.py:435`: `Colorable` includes `str` directly, which is what makes `str` satisfy `Sequence[Colorable]`. Trust class: codebase, verified at synthesis. [D30](decision-log.md#d30-no-input-causes-a-failure) closes the raising option; trust class: provided.
- **Rejected alternatives:**
  - One cell per character — rejected as a reading no caller intends, and as producing a table whose column count is a string length.
  - Raising on a bare string — rejected under [D30](decision-log.md#d30-no-input-causes-a-failure), and because no checker flags the call, so the raise would arrive at runtime only.
  - Narrowing the parameter type to exclude `str` — rejected because `Colorable` is a package-wide alias including `str` by design, and a table-local exclusion would need a bespoke type that no other construct uses.
- **Specialist owner:** `software-architect`
- **Revisit criterion:** a checker gains the ability to flag the ambiguity, making a type-level rejection available.
- **Dissent (if any):** none recorded.
- **Driven by rounds:** R1, R2
- **Dependent decisions:** —
- **Referenced in plan:** Data Model and Persistence, Decomposition and Sequencing (WU4), Testing Strategy

### D-4: Absent is a weight, not a sentinel

- **Question:** `None` cannot mean both "inherit from theme" and "explicitly absent", and every optional in the package spells inherit as `None`. The table needs a third state for rulers and for the border (C25).
- **Decision:** "Absent" is a member of the ruler-weight enum, alongside light and strong. `None` keeps its package-wide meaning of inherit-from-theme. No sentinel object is introduced, and `border=` takes the same weight-or-`None` rather than a value object.
- **Rationale:** The specification's own Terms section already defines weight as "absent, light, or strong" — the third state is not a new concept needing a new spelling, it is a value the vocabulary already names. Making it an enum member costs nothing, keeps `None` consistent with every other optional in the package, and removes any need for a sentinel whose identity callers would have to import. It also collapses the border question: a border is an edge weight, so a weight-or-`None` expresses everything `border=` needs, including turning the border off entirely as [D7](decision-log.md#d7-border-appearance-comes-from-the-theme-with-a-per-table-override) requires.
- **Evidence:** C25 (`junior-developer`, evidenced against codebase precedent — every optional in the package spells inherit as `None`). Trust class: codebase. The specification's Terms section and [D6](decision-log.md#d6-border-appearance-is-described-by-line-weights-not-by-glyphs) define the three-value weight vocabulary; trust class: provided. The four-edge junction encoding at `yuio/theme.py:1852` already represents an absent edge as the absence of its flag bits, so absent-as-a-weight maps onto the existing encoding with no translation layer. Trust class: codebase, verified at synthesis.
- **Rejected alternatives:**
  - A module-level sentinel object — rejected as a new import and a new concept for a value the weight vocabulary already names.
  - `False` for absent — rejected as untyped-feeling in a strictly checked package, and as introducing a second falsy value beside `None`.
  - A `Border` value object carrying the weight — rejected under the simpler-version gate: a weight-or-`None` satisfies every described case, and the object would carry exactly one field. Recorded in the plan's Deferred section with a reopen trigger.
- **Specialist owner:** `software-architect`
- **Revisit criterion:** the border needs to carry something a single weight cannot express — a per-edge weight, or a color distinct from the ruler color.
- **Dissent (if any):** none recorded.
- **Driven by rounds:** R1, R2
- **Dependent decisions:** D-5, D-9
- **Referenced in plan:** Data Model and Persistence, Deferred (YAGNI)

### D-5: Description sequences are positional, sparse by None, and may be short

- **Question:** Parallel row and column descriptions have no sparse addressing. The most-advertised decoration — a divider above a totals row — needs filler entries, and the specification never says whether holes are legal (C26).
- **Decision:** Description sequences are positional, may contain `None` for an undescribed row or column, and may be shorter than their axis. A `None` entry and a missing tail entry mean the same thing: nothing described, everything inherited. No mapping form is added.
- **Rationale:** [D16](decision-log.md#d16-ragged-rows-are-padded-not-rejected) already settled that surplus descriptions are ignored, which implies the sequence need not match the axis length — the only genuinely open part was holes in the middle, and permitting `None` there is the smallest change that closes it. It also relieves the advertised totals-line flow of trailing filler: because [D9](decision-log.md#d9-a-ruler-belongs-to-the-item-before-it) anchors a ruler to the item before it, the sequence can stop immediately after the described row. A mapping keyed by index would remove the leading filler too, but that is a second addressing mechanism for the same axis, and two mechanisms addressing the same edge is the shape [D2](decision-log.md#d2-the-grid-holds-content-only-and-the-two-axes-are-described-separately) rejected for rulers.
- **Evidence:** C26 (`junior-developer`, anecdotal as raised — no measurement of how bad the filler reads, which is why the mapping form is deferred rather than rejected outright). [D16](decision-log.md#d16-ragged-rows-are-padded-not-rejected) and [D9](decision-log.md#d9-a-ruler-belongs-to-the-item-before-it); trust class: provided. `None`-as-inherit is package-wide codebase precedent (C25).
- **Rejected alternatives:**
  - Requiring full-length sequences — rejected as contradicting [D16](decision-log.md#d16-ragged-rows-are-padded-not-rejected), which already ignores surplus descriptions, and as forcing filler on every caller who wants to describe one row.
  - A mapping from index to description — rejected as a second addressing mechanism for the same axis; deferred rather than dismissed, since C26's ergonomic complaint is real but unmeasured.
  - Making holes illegal while allowing short sequences — rejected as an arbitrary line: a hole and a missing tail entry express the same intent.
- **Specialist owner:** `software-architect`
- **Revisit criterion:** a caller describes a table where positional filler is unreadable at realistic row counts — at which point the mapping form is the recorded answer.
- **Dissent (if any):** `junior-developer` raised C26 as anecdotal and it is committed on precedent rather than measurement; recorded under disagree-and-commit, with the reopen trigger above.
- **Driven by rounds:** R1, R2
- **Dependent decisions:** —
- **Referenced in plan:** Data Model and Persistence, Decomposition and Sequencing (WU4), Specialist Handoffs for Implementation

### D-6: Clipping is a table-owned primitive

- **Question:** Who owns clipping — a table-side primitive that measures the overflow marker, or a fix to the shared wrapper (C12, C13)?
- **Decision:** The table owns a private clip-and-pad-to-exact-width primitive in `yuio/_table.py`. The shared wrapper is not changed, and the primitive is not exposed on `ColorizedString`.
- **Rationale:** Two measured defects sit in the shared path and both break the feature's central invariant. The wrapper's ellipsis path increments the line width by exactly one cell for the marker regardless of the marker's display width, so a themed multi-cell marker overruns the width on *every* clipped line; and clipping across a double-width character returns a line that is one cell **short**, where the specification's invariant is an equality. Fixing the wrapper would be the larger version of the same change: it is used by every other construct in the library, so its behavior would change for callers with no interest in tables, and the repository's own property test for it asserts `≤ width` and therefore currently passes on the short-line case. The table-side primitive satisfies the same evidence at a fraction of the blast radius. Keeping it private follows the same reasoning one level down — a public method is a compatibility commitment with one caller.
- **Evidence:** C12 (`junior-developer`, executed): `nowrap("abcdefgh").wrap(5, overflow="...")` returns width 7; the hard-coded single-cell increment is at `yuio/string.py`, `_add_ellipsis`, lines 1957–1976, verified at synthesis. C13 (`junior-developer`, executed): `nowrap("漢漢漢漢").wrap(4, overflow="…")` gives width 3. `test_wrap_never_exceeds_width` at `test/test_string.py:2815` asserts `≤ width` and passes on it. Trust class: codebase.
- **Rejected alternatives:**
  - Fixing the shared wrapper — rejected under the simpler-version gate: the table-side primitive satisfies the same evidence, and the wrapper is used by every other construct, so the change alters behavior for unrelated callers. Recorded in the plan's Deferred section with a reopen trigger.
  - Public `clip` and `pad` methods on `ColorizedString` — rejected as single-caller public surface, which is a compatibility commitment with no second consumer.
  - Constraining themes to one-cell overflow markers — rejected because it makes a theme-author mistake silent rather than handled, and because the existing default themes' one-cell marker is exactly what hides the defect from the suite.
- **Specialist owner:** `software-architect`, with `test-engineer` owning the multi-cell-marker test theme
- **Revisit criterion:** a second construct needs a multi-cell overflow marker, or the wrapper's short-line behavior is reported as a defect in its own right.
- **Dissent (if any):** none recorded.
- **Driven by rounds:** R1, R2
- **Dependent decisions:** D-12
- **Referenced in plan:** Architecture and Integration Points, Runtime Behavior, Decomposition and Sequencing (WU5), Deferred (YAGNI)

### D-7: Columns are normalised to a min-max pair and the allocator is pure arithmetic

- **Question:** How is the width allocator structured, given that [T1](feature-technical-notes.md#t1-column-width-selection) names three properties that are load-bearing and easy to get wrong, one of which is a vacuous-exit hole that a naive loop reaches on real input?
- **Decision:** Every column is reduced, before allocation begins, to an integer tuple of narrowest form, widest form, stated width and no-wrap flag. The allocator consumes those tuples and the chrome numbers, and returns integer widths. It touches no `ColorizedString`, no theme, no render context and no content.
- **Rationale:** This structurally eliminates [T1](feature-technical-notes.md#t1-column-width-selection)'s vacuous-exit hole rather than testing for it: with every column represented uniformly, the "every column has a stated width, so the competing set is empty and both stated stopping conditions hold vacuously" case is not a separate path but an ordinary input to the same post-condition check. It also makes the feature's central invariant verifiable before a single character is drawn, which is what allows the two highest-risk work units to be sequenced first ([D-15](#d-15-the-integer-layers-ship-and-are-verified-first)). The measurement layer above it can then be wrong in ways that distort *sharing* without corrupting *output*, because cells are re-rendered at their final allocated width regardless ([D27](decision-log.md#d27-cells-are-rendered-at-a-width-not-wrapped-afterwards), [T4](feature-technical-notes.md#t4-width-sensitive-content-must-be-given-its-width)).
- **Evidence:** C18 (`software-architect`, evidenced). [T1](feature-technical-notes.md#t1-column-width-selection) states the three properties and names the vacuous-exit hole; [D31](decision-log.md#d31-a-stated-width-is-a-request-the-budget-overrides) records it as reachable, and `RR` A24 records a surveyed implementation with a real over-width exit path of that shape, A33 and A35 recording three width defects arising from applying limits once before the loop instead of inside it. Trust class: provided for T1, web (single-source, corroborating) for `RR`. No horizontal analogue exists in the repository to inherit — `VerticalLayout` in `yuio/widget.py` distributes only vertically and implements the elasticity-proportional rule [T1](feature-technical-notes.md#t1-column-width-selection) declines. Trust class: codebase.
- **Rejected alternatives:**
  - Allocating over live column objects that carry their content — rejected because the vacuous-exit hole then becomes something to test for rather than something the structure forecloses, and because it couples the highest-risk logic to the theme and the render context, destroying the sequencing in [D-15](#d-15-the-integer-layers-ship-and-are-verified-first).
  - Proportional or caller-weighted sharing — rejected at specification stage; [T1](feature-technical-notes.md#t1-column-width-selection) forbids the weight parameter "in any form, not even as an unexposed parameter".
  - Applying stated limits once before the loop — rejected because `RR` records it as the source of three width defects in a surveyed implementation (A33, A35, V3).
- **Specialist owner:** `software-architect`, with `test-engineer` owning the property shapes
- **Revisit criterion:** a measurement the allocator needs cannot be reduced to an integer — for example, if a later alignment mode requires the allocator to know about content structure.
- **Dissent (if any):** none recorded.
- **Driven by rounds:** R1, R2
- **Dependent decisions:** D-15
- **Referenced in plan:** Runtime Behavior, Decomposition and Sequencing (WU2), Testing Strategy, Specialist Handoffs for Implementation

### D-8: The layout engine lives in a private module behind a deferred import

- **Question:** Where does the code live — all in `yuio/string.py`, in a new public `yuio/table.py`, or split?
- **Decision:** The public constructs `Table`, `Row` and `Column` live in `yuio/string.py`; the layout engine lives in a new private `yuio/_table.py`, reached by a deferred `import yuio._table` inside `Table.__colorized_str__`.
- **Rationale:** This is byte-for-byte the arrangement the repository already uses for the heaviest existing construct: `Md` is defined in `yuio/string.py` and its `__colorized_str__` performs a deferred `import yuio.doc` at line 3637. Following it costs nothing to invent and keeps import cost off the path of callers who never build a table. The privacy matters for a second, concrete reason: `test/test_public_exports.py` asserts that every public module-level name appears in `__all__`, and it does not scan private modules — so a public `yuio/table.py` would create an export surface to police that the specification never asked for, while [D18](decision-log.md#d18-tables-are-reachable-from-the-main-output-surface) already requires reachability from `yuio.string` and `yuio.io` under the same name.
- **Evidence:** C19 (`software-architect`, evidenced). The `Md` → `yuio.doc` precedent is at `yuio/string.py:3636–3637`, verified at synthesis; the parallel case `Rst` → `yuio.doc` is at `yuio/string.py:3699–3700`. `yuio/string.py` is 4339 lines. `test/test_public_exports.py` and its scanning behavior are recorded in [.discovery-notes.md](.discovery-notes.md). Trust class: codebase.
- **Rejected alternatives:**
  - Everything in `yuio/string.py` — rejected because the file is already 4339 lines and three of the four files this feature touches changed within the last week, so concentrating the addition there maximises rebase friction for no benefit.
  - A public `yuio/table.py` — rejected as an import path and export surface nobody asked for, and as redundant beside [D18](decision-log.md#d18-tables-are-reachable-from-the-main-output-surface)'s dual reachability. Recorded in the plan's Deferred section with a reopen trigger.
  - Splitting the engine further into separate layout and drawing objects — rejected as abstraction ahead of a third concrete use. Recorded in the plan's Deferred section.
- **Specialist owner:** `software-architect`
- **Revisit criterion:** the table surface outgrows what `string.py` can carry, measured by the file rather than by preference; or a second construct needs the layout engine, at which point its privacy is re-examined.
- **Dissent (if any):** none recorded.
- **Driven by rounds:** R1, R2
- **Dependent decisions:** D-15
- **Referenced in plan:** Outcome, Architecture and Integration Points, Deferred (YAGNI)

### D-9: The theme surface is minimal and the junction accessor is private

- **Question:** What does `yuio/theme.py` gain, given that the existing `TableJunction` flags and the two 162-entry symbol tables are unreachable, that the previous accessor system was deliberately deleted, and that specification Open item 2 asks whether restoring reachability should be public?
- **Decision:** The theme gains a ruler-weight enum, a four-edge-to-`TableJunction` encoder, one **private** accessor and the two scalar defaults (default border weight, default ruler weight). The accessor returns a **one-cell default** on a miss, not the empty string. No managed-attribute dictionary is restored, and no accessor is mirrored onto `ReprContext`.
- **Rationale:** Two separate arguments converge. On surface: [D6](decision-log.md#d6-border-appearance-is-described-by-line-weights-not-by-glyphs) explicitly rejects per-junction overrides, so restoring the managed-attribute machinery would build support for a capability the specification rejects — and a public accessor would re-open a decision the repository took once already, by deleting the previous system a month after it landed. Shipping the accessor private leaves that decision available rather than pre-empting it, which is what specification Open item 2 asks for. On the miss behavior: the obvious move is to mirror `get_msg_decoration`, which returns `""` on a miss — but the table's invariant is a width equality, and 350 of the 512 representable flag combinations are absent from the tables, so a zero-width return would silently produce a short line rather than a visible wrong character. A one-cell default fails visibly and keeps the invariant true.
- **Evidence:** C20 (`software-architect` and `junior-developer`, evidenced) for the minimal surface; C21 (`test-engineer`, evidenced by execution) for the one-cell default — `get_msg_decoration` returns `""` on a miss and `test/test_theme.py:349–352` asserts it, verified at synthesis. `TableJunction` is at `yuio/theme.py:1852` with `_TABLE_SYMBOLS_UNICODE` at 1885 and `_TABLE_SYMBOLS_ASCII` at 1914; `_ThemeMeta._managed_attrs` carries the machinery C20 declines. Trust class: codebase. `RR` V5 records that the accessor system shipped in `41a7092` and was deleted in `0e08917`; trust class: web/provided, corroborated by the repository's own git history.
- **Rejected alternatives:**
  - Mirroring `get_msg_decoration`'s `""`-on-miss behavior — rejected because 350 of 512 combinations are absent, so the failure mode is a silently short line rather than a visibly wrong character, and the feature's whole invariant is the width equality.
  - Restoring the managed-attribute dictionary with per-junction overrides — rejected as machinery supporting a capability [D6](decision-log.md#d6-border-appearance-is-described-by-line-weights-not-by-glyphs) explicitly rejects. Recorded in the plan's Deferred section.
  - A public accessor — rejected for this version because it re-opens a decision deliberately taken in `0e08917`; specification Open item 2 stays open rather than being answered by implementation convenience.
  - `ReprContext.get_table_symbol` mirroring the existing decoration accessor — rejected as a single-caller abstraction. Recorded in the plan's Deferred section.
- **Specialist owner:** `software-architect`, with `test-engineer` owning the totality test
- **Revisit criterion:** the maintainer resolves specification Open item 2 in favor of a public capability, or a second construct needs junction characters.
- **Dissent (if any):** none recorded.
- **Driven by rounds:** R1, R2
- **Dependent decisions:** D-10
- **Referenced in plan:** Outcome, Architecture and Integration Points, External Interfaces, Decomposition and Sequencing (WU3), Testing Strategy, Definition of Done, Open Items

### D-10: Junctions are checked against an independent Unicode oracle

- **Question:** How are junction characters verified, given that the repertoire is known to have contained a wrong entry and that any check derived from the implementation's own lookup would have recorded the wrong character as expected?
- **Decision:** Build an oracle that derives the expected character for each four-edge combination from `unicodedata` character names, independently of the lookup under test, and assert the rendered junctions against it over small tables built to realise each combination.
- **Rationale:** [T2](feature-technical-notes.md#t2-junction-appearance-is-derived-not-authored) states the requirement — the weight-to-character mapping must be stated independently of the lookup under test — and round one established that it is cheap to satisfy: roughly 45 lines, standard library only, no new dependency in a package whose single runtime dependency is a load-bearing constraint. The oracle's discriminating power is demonstrated rather than asserted: restoring the historical defect makes it fail. It is also the only check that can support the specification's claim that no combination of settings produces an inconsistent corner, because it is the only one that enumerates the combinations from outside.
- **Evidence:** C16 (`test-engineer`, evidenced by execution): 126 of 162 entries match exactly, 36 are legitimate substitutions, 0 failures; restoring the historical defect makes it fail. Trust class: codebase. [T2](feature-technical-notes.md#t2-junction-appearance-is-derived-not-authored) for the requirement and for the record that the wrong entry was the only mismatch among 162 (`RR` A72, V5). C17 (`junior-developer`, evidenced by execution): the heavy family is a bijection, 81 combinations to 81 distinct characters; the double family maps 81 onto 46, so 35 entries are hand-authored approximations — which is why the oracle asserts exact match on the heavy family and records the double family's entries as substitutions.
- **Rejected alternatives:**
  - Golden files of rendered tables — rejected because a golden records what the implementation produced, which for the historical defect would have been the wrong character; this is [T2](feature-technical-notes.md#t2-junction-appearance-is-derived-not-authored)'s own argument. Covered more broadly by [D-11](#d-11-no-golden-files-for-this-feature).
  - Asserting against the implementation's `_TABLE_SYMBOLS_*` tables — rejected for the same reason: the test and the implementation would share a faulty source.
  - Reviewing the 35 double-family approximations by hand as part of this work — deferred: one strong family is fixed for this version, so those entries are off the shipping path. Recorded in the plan's Deferred section.
- **Specialist owner:** `test-engineer`
- **Revisit criterion:** the strong family becomes selectable, bringing the double-family entries onto the shipping path.
- **Dissent (if any):** none recorded.
- **Driven by rounds:** R1, R2
- **Dependent decisions:** D-11
- **Referenced in plan:** Decomposition and Sequencing (WU3, WU7), Testing Strategy, Definition of Done, Specialist Handoffs for Implementation

### D-11: No golden files for this feature

- **Question:** Should the table renderer's output be pinned with `pytest-regressions` golden files, as `test_doc`, `test_hl`, `test_md` and `test_rst` do for their renderers?
- **Decision:** No golden files are added for this feature. Assertions are direct, as the rest of `test/test_string.py` already does.
- **Rationale:** Three independent reasons, any one of which would be sufficient. No `test_string` golden directory exists, so this would be establishing a new pattern for the module rather than following one. The golden serialiser joins rendered lines with newlines, so zero lines and one empty line serialise identically — which is precisely [D17](decision-log.md#d17-an-empty-table-emits-nothing)'s case, meaning a golden would pass under either behavior for the one case the specification went out of its way to make assertable. And a golden blesses the implementation's own faults, which is the argument [T2](feature-technical-notes.md#t2-junction-appearance-is-derived-not-authored) already makes against checking junctions with the implementation's lookup — the feature's riskiest output is exactly the output a golden cannot police.
- **Evidence:** C23 (`test-engineer` and `junior-developer`, evidenced). Existing golden directories are `completers`, `test_doc`, `test_hl`, `test_md`, `test_rst` — no `test_string`; two existing golden files demonstrate the zero-lines/one-empty-line collision. Recorded in [.discovery-notes.md](.discovery-notes.md), trust class: codebase. `RR` A74 records that the repository pins renderer output with golden files, which is the precedent being declined rather than overlooked.
- **Rejected alternatives:**
  - Golden files for rendered tables — rejected on all three grounds above.
  - Golden files for junction output only — rejected because that is the output with the strongest independent oracle available ([D-10](#d-10-junctions-are-checked-against-an-independent-unicode-oracle)), so a golden would add the weaker check to the case that least needs it.
- **Specialist owner:** `test-engineer`
- **Revisit criterion:** the golden serialiser distinguishes zero lines from one empty line **and** an independent oracle exists for whatever the golden would pin.
- **Dissent (if any):** none recorded.
- **Driven by rounds:** R1, R2
- **Dependent decisions:** —
- **Referenced in plan:** Testing Strategy, Definition of Done, Deferred (YAGNI)

### D-12: The width property test asserts equality, not an upper bound

- **Question:** The repository's established property-test shape asserts that a wrapped result never exceeds its width. The table's invariant is that every line is exactly the same width. Which shape does the table's property test take?
- **Decision:** The table's width property test asserts **equality** — every line of a rendered table has the same display width, and that width equals the smaller of the allocated total and the width given. The `≤ width` shape is not reused.
- **Rationale:** The two are not interchangeable, and the difference is not theoretical: clipping across a double-width character currently returns a line one cell *short*, and the repository's existing `≤ width` property test passes on it. The specification states the invariant as an equality and calls a violation a defect rather than a cosmetic difference, because alignment is the entire value of a table — a short line breaks alignment exactly as a long one does. Reusing the weaker shape would leave the feature's central invariant unpoliced in the one direction its measured defect actually goes.
- **Evidence:** C13 (`junior-developer`, evidenced by execution): `nowrap("漢漢漢漢").wrap(4, overflow="…")` gives width 3. `test_wrap_never_exceeds_width` is at `test/test_string.py:2815`, verified at synthesis. Trust class: codebase. The specification's Outcome section states the invariant as an equality. `RcCompare` in `test/conftest.py` already raises on rows of unequal display width, so the repository has the stronger check available in its fixtures; trust class: codebase, recorded in [.discovery-notes.md](.discovery-notes.md).
- **Rejected alternatives:**
  - Reusing the `≤ width` shape for consistency with `test_wrap_never_exceeds_width` — rejected because it passes on the measured short-line defect, which is the failure mode this feature is most exposed to.
  - Asserting equality only on the final rendered table and not on the allocator — rejected because it would move the check above the layer where it can be exercised exhaustively over integers ([D-7](#d-7-columns-are-normalised-to-a-min-max-pair-and-the-allocator-is-pure-arithmetic)).
- **Specialist owner:** `test-engineer`
- **Revisit criterion:** the specification's invariant is weakened from an equality to a bound.
- **Dissent (if any):** none recorded.
- **Driven by rounds:** R1, R2
- **Dependent decisions:** —
- **Referenced in plan:** Decomposition and Sequencing (WU6), Testing Strategy, Definition of Done

### D-13: The no-raise property is asserted below the render context catch-all

- **Question:** [D30](decision-log.md#d30-no-input-causes-a-failure) commits that no input causes a failure. How is that asserted, given that `ReprContext.str` catches every exception and returns a red error string?
- **Decision:** The no-raise property is asserted by invoking `Table.__colorized_str__(ctx)` directly, below the catch-all. The rendered-output assertion is kept alongside it: the result must also be a well-formed table rather than an error string.
- **Rationale:** A no-raise test written the obvious way — call the public render path over a corpus of degenerate inputs and observe that nothing propagates — is assertion-free and passes with the implementation completely broken, because `ReprContext.str` catches everything at `yuio/string.py:2771`, logs it, and returns an inverse-red error string. That is a test that reports success on total failure, which is worse than no test. Asserting below the catch-all restores the property to something the suite can actually see, and pairing it with a shape assertion on the output covers the case where the renderer returns garbage without raising.
- **Evidence:** C15 (`test-engineer` and `software-architect`, evidenced by execution). The catch-all is at `yuio/string.py:2771–2777`: `except Exception as e:` → `yuio._logger.exception("error in repr context")` → returns a `ColorizedString` styled `STYLE_INVERSE | FORE_RED`. Verified at synthesis. Trust class: codebase.
- **Rejected alternatives:**
  - Calling `ctx.str(table)` over a degenerate corpus and asserting nothing propagates — rejected as assertion-free; it passes with the implementation broken.
  - Asserting only that the rendered output does not carry the error style — rejected as an indirect proxy that depends on the error style staying distinguishable from content a caller might legitimately produce.
  - Removing or bypassing the catch-all in tests via monkeypatching — rejected as changing the code under test; calling the inner method directly achieves the same with no patching.
- **Specialist owner:** `test-engineer`
- **Revisit criterion:** `ReprContext.str` stops swallowing exceptions.
- **Dissent (if any):** none recorded.
- **Driven by rounds:** R1, R2
- **Dependent decisions:** —
- **Referenced in plan:** Runtime Behavior, Decomposition and Sequencing (WU6), Testing Strategy, Definition of Done

### D-14: The rendered table is emitted as a no-wrap block

- **Question:** The width invariant can hold inside the table and be destroyed on the way out. What marks the boundary between the table and the general output routine?
- **Decision:** `Table.__colorized_str__` marks the whole rendered block no-wrap before returning it. The general output routine is not changed, and callers are not asked to wrap tables in a no-wrap region themselves.
- **Rationale:** Measured: a ten-cell-wide three-line block returned lines of width 7, 9 and 1 through `io.info`, because the output routine strips trailing padding and background color; the same block placed in a no-wrap region survived intact. Trailing padding is not decorative here — it is what makes every line the same width, and background color is how a row or column color is visible across a cell's full width ([D12](decision-log.md#d12-both-rows-and-columns-may-carry-a-color)). Marking inside the construct puts the guarantee where the guarantee is made, so it holds for every caller and every output surface rather than depending on each call site.
- **Evidence:** C14 (`junior-developer` and `software-architect`, evidenced by execution, both directions). Trust class: codebase. `Wrap` already demonstrates the pattern of a construct marking the result it produces rather than relying on its caller (`RR` A60, and [D27](decision-log.md#d27-cells-are-rendered-at-a-width-not-wrapped-afterwards)).
- **Rejected alternatives:**
  - Relying on callers to place tables inside a no-wrap region — rejected because the invariant is the feature's stated guarantee, and a guarantee conditional on call-site discipline is not one.
  - Changing the general output routine to stop stripping trailing padding — rejected on blast radius: it is used by every output path in the library, and the stripping is desirable for ordinary text.
  - Documenting the limitation instead — rejected because it converts the feature's central invariant into a caveat.
- **Specialist owner:** `software-architect`
- **Revisit criterion:** the nesting verification in OI-4 shows the marking does not survive an intermediate construct — which would change *where* the marking is applied, not whether.
- **Dissent (if any):** none recorded.
- **Driven by rounds:** R1, R2
- **Dependent decisions:** —
- **Referenced in plan:** Runtime Behavior, Decomposition and Sequencing (WU8), Testing Strategy, Definition of Done, Open Items

### D-15: The integer layers ship and are verified first

- **Question:** In what order is the feature built, given that three of the questions round one raised — theme color names, the number predicate, per-line versus block alignment — are unresolved and that the maintainer chose to continue rather than pause?
- **Decision:** Build and property-test the chrome model, the degradation ladder and the width allocator first, as pure arithmetic over integers, before anything touches the theme, the public surface, colors or alignment. The theme junction surface is independent of all of them and may be worked in parallel.
- **Rationale:** The feature's central invariant is won or lost in the allocator and the ladder, and neither needs a theme, a color, a character or a rendered string — a consequence of [D-7](#d-7-columns-are-normalised-to-a-min-max-pair-and-the-allocator-is-pure-arithmetic)'s normalisation. Sequencing them first means the highest-risk logic is exhaustively verifiable while every unresolved question is still unresolved, and it makes the unresolved questions cheap: each one sits strictly above the integer layers. It also matches the maintainer's own framing of the alignment answer — with left as the default, everything below the alignment layer ships independently. The alternative orderings all invert this: starting from the API or the theme puts the least-risky, most-reversible work first and defers the exhaustively-checkable work until it can only be checked through rendering.
- **Evidence:** C18 (`software-architect`) for the normalisation that makes it possible; C5 (`software-architect`) for the observation that a left default unblocks everything below the alignment layer, confirmed by the maintainer's answer in R2. [T1](feature-technical-notes.md#t1-column-width-selection) for the three load-bearing allocator properties and the vacuous-exit hole; [D36](decision-log.md#d36-the-degradation-ladder-starts-at-column-rulers) for the ladder order. Trust class: provided for the maintainer's schedule answer; codebase for the normalisation feasibility.
- **Rejected alternatives:**
  - Theme-first — rejected because the theme carries the one dependency that is genuinely blocked (color path names, Dep1), so starting there stalls on an external decision while the risky logic waits.
  - API-first, then the engine — rejected because it front-loads the most reversible work and leaves the invariant unverifiable until rendering exists.
  - Building the whole renderer as one unit — rejected because the invariant would then only be observable through rendered output, forfeiting the exhaustive integer property tests that [D-7](#d-7-columns-are-normalised-to-a-min-max-pair-and-the-allocator-is-pure-arithmetic) makes available.
  - Pausing to sharpen the specification before building anything — rejected by the maintainer in R2; the round-one gate trip stands on the record, and the three areas it flagged all sit above the integer layers.
- **Specialist owner:** `project-manager`, handing each unit to its owning specialist
- **Revisit criterion:** an integer layer turns out to need a measurement it cannot take without rendering.
- **Dissent (if any):** the round-one deterministic recommendation was "pause and sharpen the spec", computed from a spec-maturity gate that tripped on both conditions. The maintainer overrode it explicitly. Recorded under disagree-and-commit: the gate trip and its two satisfied conditions stay on the record in [implementation-iteration-history.md](implementation-iteration-history.md), and the mitigating evidence is that all three T-note contradictions were discharged by the correction pass and every surviving spec-level finding sits above the first slice.
- **Driven by rounds:** R1, R2
- **Dependent decisions:** D-16
- **Referenced in plan:** Implementation Approach (summary), Decomposition and Sequencing

### D-16: The alignment layer ships after the public surface

- **Question:** Does `Column` ship with an `align=` field, given that the default is left, that right and centered are unblocked, and that whether alignment applies per line or to the cell block is unanswered (C7)?
- **Decision:** The first slice ships `Column` **without** `align=`. The alignment layer is a separate, later work unit that adds `align=` as a keyword-only field with left, right and centered; left remains the default. `Align.INFERRED` and `Align.DECIMAL` are additive enum members once the number predicate exists.
- **Rationale:** Under left alignment the unanswered question is unobservable: padding each line of a cell to the column width and padding the cell block's bounding box to the column width give the same result, because every line of a block starts at column zero. It becomes observable only for right and centered — where getting it wrong destroys a pre-laid-out block, which is the exact failure [T4](feature-technical-notes.md#t4-width-sensitive-content-must-be-given-its-width) and [D27](decision-log.md#d27-cells-are-rendered-at-a-width-not-wrapped-afterwards) exist to prevent, arriving from the other direction. Shipping without the field means the first slice does not have to answer it, and adding a keyword-only field later is additive. This is the maintainer's own schedule framing applied to the API: everything below the alignment layer ships independently.
- **Evidence:** Maintainer's answer in R2 naming left as the default and the schedule consequence; trust class: provided. C5 (`software-architect`, evidenced against specification line 43 and [D5](decision-log.md#d5-alignment-choices-and-what-inference-means)) for the blocking analysis. C7 (`junior-developer`, anecdotal as raised) for the per-line-versus-block question. C33 (`project-manager`, R2) for the derivation that the question is unobservable under left alignment. Specification Open item 4 and the absence of any number predicate in the package ([.discovery-notes.md](.discovery-notes.md), Gaps) for the inferred and decimal deferral; trust class: codebase.
- **Rejected alternatives:**
  - Shipping `align=` with only `Align.LEFT` accepted — rejected as a parameter with one legal value, which is the configuration-knob-nobody-sets shape the YAGNI rule rejects.
  - Shipping left, right and centered in the first slice — rejected because it requires answering C7 before the first ship, and C7 is a specification-level question the maintainer chose not to pause for.
  - Blocking the whole feature until the alignment questions resolve — rejected: it makes the first ship depend on Dep2, which has no owner-committed date and no existing predicate to inherit.
- **Specialist owner:** `software-architect`
- **Revisit criterion:** OI-5 is answered, at which point right and centered land; Dep2 lands, at which point inferred and decimal land.
- **Dissent (if any):** none recorded.
- **Driven by rounds:** R1, R2
- **Dependent decisions:** —
- **Referenced in plan:** External Interfaces, Decomposition and Sequencing (WU9), Open Items

### D-20: The full public signatures

- **Question:** WU4 builds `Table`, `Row` and `Column`, but the field sets were never enumerated. The plan said "alignment and width limits" while the allocator consumed a four-tuple, so a reader could not tell how many fields exist or what types they take.
- **Decision:** The three signatures are:

  ```
  Table(cells, /, *, headers=None, rows=None, columns=None,
        border=None, padding=None, width=None)
  Row(*, color=None, ruler=None)
  Column(*, color=None, ruler=None,
         width=None, min_width=None, max_width=None, no_wrap=False)
  ```

  `cells` is `Sequence[Sequence[Colorable] | str | ColorizedString]`; a bare string is one cell ([D-3](#d-3-a-bare-string-supplied-where-a-row-is-expected-is-one-cell)). `headers` is `Sequence[Colorable] | None`. `rows` and `columns` are `Sequence[Row | None] | None` and `Sequence[Column | None] | None` ([D-5](#d-5-description-sequences-are-positional-sparse-by-none-and-may-be-short)). `border` is `TableWeight | None` ([D-4](#d-4-absent-is-a-weight-not-a-sentinel)). `padding` is `int | None`. `width` is `int | None`. `color` is `Color | str | None`, accepting a resolved color or a color path, resolved through the existing context conversion. Every field defaults, so `Row()` and `Column()` are valid filler. All three classes are final and immutable.
- **Rationale:** Four width fields rather than two, because the specification already commits to behavior for each: a stated width the budget overrides, a stated minimum exceeding a stated maximum, every column stated, and a column withdrawn from sharing ([D31](decision-log.md#d31-a-stated-width-is-a-request-the-budget-overrides)). Two fields would leave one of those rows unreachable and require striking it. `color` accepts a path *or* a resolved color because that is what makes [D-24](#d-24-the-heading-exclusion-compares-the-stored-color-not-the-resolved-one) work: the stored value is comparable, where a resolved color is not.
- **Evidence:** Maintainer's decision. Trust class: provided. `Colorable` at `yuio/string.py:435` includes `str`, which is what makes the bare-string case reachable; the color-conversion entry point is `ReprContext.to_color`. Trust class: codebase.
- **Rejected alternatives:**
  - `width` and `no_wrap` only — rejected because it makes [D31](decision-log.md#d31-a-stated-width-is-a-request-the-budget-overrides)'s minimum-exceeds-maximum row unreachable, so a committed behavior would have to be struck.
  - A single width-specification object — rejected under the simpler-version gate: a new type to import and learn for a case four plain optional fields already express.
- **Specialist owner:** `software-architect`
- **Revisit criterion:** a described need the four fields cannot express.
- **Dissent (if any):** none recorded.
- **Driven by rounds:** R3
- **Dependent decisions:** D-21, D-24
- **Referenced in plan:** Data Model and Persistence, External Interfaces, Decomposition and Sequencing (WU4)

### D-21: Ruler weight is a string-valued enum, not an integer

- **Question:** Should the weight vocabulary be a new `TableWeight` enum, or a bare integer on the zero-to-two scale `Hr` already uses? The integer option would dissolve the vocabulary collision ([D25](decision-log.md#d25-table-rulers-are-separate-vocabulary-from-the-existing-horizontal-rule), OI-7) rather than documenting around it.
- **Decision:** `TableWeight`, an `Enum` with members `NONE`, `LIGHT` and `STRONG` whose values are their own names, following the `ListMarkerKind` precedent at `yuio/doc.py:920`. Exported from `yuio.string` and mirrored from `yuio.io`.
- **Rationale:** Falsy collision decides it. On an integer scale, `0` means absent and `None` means inherit, and both are falsy — so any `if not ruler` test conflates two states with different meanings. That is exactly the one-spelling-two-meanings defect [D-4](#d-4-absent-is-a-weight-not-a-sentinel) was created to eliminate, re-entering through a different door. An enum member is truthy, so the two remain distinguishable by construction rather than by reviewer vigilance. A distinct type also keeps the collision with `Hr`'s numbering visible to all three checkers, which is what OI-7 wanted and what a shared integer would hide.
- **Evidence:** Maintainer's decision after the alternative was put to them explicitly. Trust class: provided. `Hr`'s numeric weight and its `hr/{weight}/{position}` decoration keys are at `yuio/theme.py:1320-1333`; the string-valued enum precedent is `ListMarkerKind` at `yuio/doc.py:920`. Trust class: codebase.
- **Rejected alternatives:**
  - A bare integer unified with `Hr` — genuinely attractive, since it dissolves OI-7 and adds no public type. Rejected on the falsy collision, and secondarily because the two scales name different things: `Hr`'s weight selects a decoration string set, a table weight is an edge input to junction derivation.
  - An integer scale where `None` is the only spelling of absent — rejected because it breaks the package-wide convention that `None` means inherit.
  - An `IntEnum` valued to match the junction flag encoding — rejected as coupling a public vocabulary to a private encoding.
- **Specialist owner:** `software-architect`
- **Revisit criterion:** a third weight family lands, at which point whether `Hr` can express it is worth re-asking.
- **Dissent (if any):** none recorded.
- **Driven by rounds:** R3
- **Dependent decisions:** —
- **Referenced in plan:** Data Model and Persistence, External Interfaces, Decomposition and Sequencing (WU3)

### D-22: The table color paths, and OI-1 closed without waiting on the theme work

- **Question:** OI-1 held that the heading color could not be distinguished from the cell color on a theme defining neither path, so [D21](decision-log.md#d21-inference-ignores-heading-colored-and-empty-cells)'s exclusion would catch all cells or none.
- **Decision:** Four paths, joining the existing families: `msg/text:table/heading`, `msg/text:table/cell`, `msg/decoration:table/ruler`, `msg/decoration:table/border`. OI-1's blocking half is closed separately by [D-24](#d-24-the-heading-exclusion-compares-the-stored-color-not-the-resolved-one), so the feature does not wait on the in-flight theme work.
- **Rationale:** The names follow the existing convention exactly — `msg/text:admonition/body/...` for text and `msg/decoration:heading` for decorations — so tables join a family rather than inventing one. Naming them costs nothing and unblocks the sugar, which has to apply *some* path.
- **Evidence:** The existing path families are in `yuio/theme.py`. Trust class: codebase, enumerated during this pass.
- **Rejected alternatives:** A `table/...` top-level family outside `msg/` — rejected as inconsistent with every other renderable decoration.
- **Specialist owner:** `software-architect`
- **Revisit criterion:** the in-flight theme work names them differently, in which case these move.
- **Dissent (if any):** none recorded.
- **Driven by rounds:** R3
- **Dependent decisions:** D-24
- **Referenced in plan:** Architecture and Integration Points, Data Model and Persistence

### D-24: The heading exclusion compares the stored color, not the resolved one

- **Question:** [D21](decision-log.md#d21-inference-ignores-heading-colored-and-empty-cells) excludes cells "carrying the heading color" from alignment inference. Comparing *resolved* colors fails on any theme where the heading and cell paths resolve alike — including a theme defining neither, where both are the empty color and compare equal.
- **Decision:** Compare the color **as stored on the description** — the path string or resolved color the caller passed — not the color it resolves to at render time. The `headers=` sugar stores the heading path; a hand-written stacked heading row stores the same path; both are excluded, whatever the theme does with it.
- **Rationale:** This closes OI-1's blocking half independently of the theme work, which was the only thing making that item block anything. It does not re-open [D3](decision-log.md#d3-headings-are-an-authoring-convenience-not-a-structural-concept): what D3 rejected was heading-ness as an *authoring surface* that callers set, and this is an internal comparison over a value the caller already supplies for an unrelated reason. It also generalises correctly — a caller marking their own heading rows for stacked headings gets the same exclusion the sugar gets, which a hidden flag set only by the sugar would not give them.
- **Evidence:** Verified by execution: on a theme defining neither path, the two resolve to the same empty color and compare equal, so a resolved-color comparison excludes every cell or none. Trust class: codebase.
- **Rejected alternatives:**
  - An internal flag set by the sugar — rejected because a hand-written heading row would not carry it, so stacked headings and heading columns would silently behave differently from the sugar.
  - Waiting for the theme work to guarantee distinct colors — rejected because a user theme could still make them equal, so the guarantee would not hold.
- **Specialist owner:** `software-architect`
- **Revisit criterion:** `color` stops accepting a path, at which point there is nothing stable to compare.
- **Dissent (if any):** none recorded.
- **Driven by rounds:** R3
- **Dependent decisions:** —
- **Referenced in plan:** Data Model and Persistence, Open Items

### D-25: Alignment applies per line, except to pre-laid-out blocks

- **Question:** OI-5. When a cell wraps to several lines in a right- or centre-aligned column, is each line aligned within the column, or is the block aligned as a unit?
- **Decision:** Per line, except that content which laid itself out — returned as a no-wrap block — is aligned as a single unit, preserving its internal geometry.
- **Rationale:** The two readings are indistinguishable under left alignment, which is why this never blocked WU1–WU8. They diverge for right and centre, and each is correct for exactly one content kind: prose and numbers want each line aligned, while a nested table or a highlighted snippet is destroyed if its border rows shift independently of its content rows — the failure [T4](feature-technical-notes.md#t4-width-sensitive-content-must-be-given-its-width) exists to prevent, arriving from the other direction. The distinction is the same one [D27](decision-log.md#d27-cells-are-rendered-at-a-width-not-wrapped-afterwards) already draws and is readable from the block itself, so it needs no new type inspection.
- **Evidence:** Maintainer's decision. Trust class: provided. That self-laying-out constructs return no-wrap blocks was verified by execution across `Md`, `Hl`, `Wrap` and `Hr`. Trust class: codebase.
- **Rejected alternatives:**
  - Always per line — rejected because it destroys nested pre-laid-out content.
  - Always per block — rejected because multi-line prose then keeps a ragged right edge inside a right-aligned column, which reads as a defect.
- **Specialist owner:** `software-architect`
- **Revisit criterion:** a content kind appears that is neither wrapped by the table nor returned as a no-wrap block.
- **Dissent (if any):** none recorded.
- **Driven by rounds:** R3
- **Dependent decisions:** —
- **Referenced in plan:** Decomposition and Sequencing (WU9), Open Items

### D-26: The number predicate, defined conservatively

- **Question:** OI-2. What counts as a number for inferred and decimal alignment?
- **Decision:** A cell counts as a number when its rendered plain text, stripped of surrounding whitespace, is an optional `+` or `-` sign followed by ASCII digits containing at most one decimal point. `-3`, `2.5`, `.5` and `5.` count. Thousands separators, exponent notation, infinities, NaN, trailing units and non-ASCII digits do not. A decimal-aligned column's width is the widest integer part including sign, plus one for the point where any cell has one, plus the widest fractional part.
- **Rationale:** The maintainer chose to define it now rather than defer. Narrow is the safe direction: widening the predicate later only causes more columns to align, which is additive, whereas narrowing it would re-align columns that previously aligned. The width rule is recorded with the predicate because decimal alignment demands more width than the column's longest line, so it changes [T1](feature-technical-notes.md#t1-column-width-selection)'s inputs and not merely the rendering step — which is why it is its own work unit rather than a variant inside the alignment layer.
- **Evidence:** Maintainer's decision. Trust class: provided. No number-parsing predicate exists anywhere in the package to inherit, confirmed during discovery, so this is a new rule rather than a reused one. Trust class: codebase.
- **Rejected alternatives:**
  - Leaving it deferred — the standing recommendation, since WU9 ships without it; overridden by the maintainer.
  - A permissive predicate accepting what float parsing accepts plus separators — rejected as pulling in infinities and exponent notation whose decimal-point alignment is undefined, each adding a case the width rule must handle.
- **Specialist owner:** `software-architect`
- **Revisit criterion:** real data that ought to align and does not.
- **Dissent (if any):** none recorded.
- **Driven by rounds:** R3
- **Dependent decisions:** —
- **Referenced in plan:** Decomposition and Sequencing (WU10), Open Items
