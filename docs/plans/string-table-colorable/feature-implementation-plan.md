# Feature Implementation Plan: Table rendering for lazily-formatted strings

A fixed-width table construct for `yuio.string`, built once and rendered lazily into whatever width it lands in. The implementation posture is **integers first**: the width allocator and the chrome-degradation ladder — the highest-risk logic and the only part the feature's central invariant actually rests on — are built and verified as pure arithmetic before anything touches the theme, the public surface, or alignment ([D-15](artifacts/implementation-decision-log.md#d-15-the-integer-layers-ship-and-are-verified-first)).

## Source Specification

- **Feature specification:** [feature-specification.md](feature-specification.md)
- **Specification decision log:** [artifacts/decision-log.md](artifacts/decision-log.md)
- **Specification team findings:** [artifacts/team-findings.md](artifacts/team-findings.md)
- **Committed technical notes:** [artifacts/feature-technical-notes.md](artifacts/feature-technical-notes.md)
- **Project discovery notes:** [artifacts/.discovery-notes.md](artifacts/.discovery-notes.md)
- **Background research:** [../../research/table-layout-algorithm.md](../../research/table-layout-algorithm.md), cited throughout the spec artifacts as `RR`
- **Specification decisions this plan inherits:** D1–D36 (all of them; D34, D35 and D36 were added during the correction pass that preceded this plan)
- **Specification open items this plan must respect or resolve:** Open items 2, 3, 4, 5, 6. **Open item 1 is discharged** — commit `18cb1eb` corrected the wrong junction character (`0x03C` is now `┏`) and landed the wrapping width-accounting fix the spec named as a blocking prerequisite.

## Outcome

When this plan is executed, `yuio.string` exposes `Table`, `Row`, `Column` and a ruler-weight enum, mirrored under the same names from `yuio.io`. A caller passes a grid of anything the library can already print, optionally names the columns, optionally describes the two axes, and prints it. The rendered result is a rectangular block whose every line — content, ruler and border alike — has exactly the same display width, never exceeding the width it was given, at every width down to one cell. The layout engine lives in a private `yuio/_table.py` reached through a deferred import ([D-8](artifacts/implementation-decision-log.md#d-8-the-layout-engine-lives-in-a-private-module-behind-a-deferred-import)); `yuio/theme.py` gains a small junction surface and nothing else ([D-9](artifacts/implementation-decision-log.md#d-9-the-theme-surface-is-minimal-and-the-junction-accessor-is-private)).

## Context

- **Driving constraint:** the specification is complete and reviewed, the two prerequisites it named as blocking are discharged on `main` (`18cb1eb`), and the maintainer chose to continue rather than pause after the round-one spec-maturity gate tripped. The three areas the gate flagged all sit below the alignment layer, which this plan schedules last — so continuing costs nothing that a pause would have bought.
- **Stakeholders:** the **repository maintainer**, who owns the code after ship and for whom success is a construct that behaves like the other fifteen lazily-formatted constructs and adds no runtime dependency; **calling programs**, for whom success is that a table printed into any width stays aligned; **the theme**, for which success is that appearance stays describable as line weights and never as glyphs ([D6](artifacts/decision-log.md#d6-border-appearance-is-described-by-line-weights-not-by-glyphs)).
- **Future-state concern:** `yuio/string.py` is already 4339 lines and three of the four files this plan touches changed in the last week. The layout engine is kept out of `string.py` so the feature's growth does not compound that, and the theme surface is kept minimal so a later decision to expose junction selection is still available rather than pre-empted.
- **Out-of-scope boundary:** everything the spec's Out of scope and Deferred sections name — document integration, spanning cells, bidirectional text, interactivity, pagination, single-line output surfaces — plus, from this planning round, inferred and decimal alignment (blocked on spec Open item 4) and any wide-script break rule in the shared wrapper ([D34](artifacts/decision-log.md#d34-wide-script-wrapping-is-a-wrapper-concern-not-a-table-concern)).

## Team Composition and Participation

| Specialist | Status | Key Input |
|------------|--------|-----------|
| `project-manager` | Coordinator | Facilitated R1 and R2, ran the YAGNI gate over every proposed item, and recorded the committed public API shape that existed in no artifact ([D-1](artifacts/implementation-decision-log.md#d-1-the-committed-public-api-shape)) |
| `software-architect` | Active | Normalise every column to a `(min, max)` pair and make the allocator pure arithmetic (C18); public constructs in `string.py` with the engine in a private `_table.py` behind a deferred import, matching the existing `Md` → `yuio.doc` arrangement (C19); no new abstraction is needed at the width seam (C22); T1's wide-script justification and T4's structural-minimum claim are both false as written (C1, C3) |
| `test-engineer` | Active | An independent junction oracle is buildable from `unicodedata` in ~45 lines, stdlib only (C16); the theme accessor must return one cell, not `""`, because 350 of 512 representable combinations are absent from the tables (C21); do not introduce golden files for this module (C23); `ReprContext.str` swallows every exception, so a naive no-raise test is assertion-free (C15) |
| `junior-developer` | Reframer | Four usability traps against the committed API (C24, C25, C26, C27) plus the `width=` wording discrepancy (C28); the ladder's first rung recovered zero width (C6); probing an elastic cell at a sentinel width materialises 100,000,000 cells in 29 ms (C2); the wrapper's overflow marker is hard-coded at one cell and clipping across a double-width character returns a short line (C12, C13) |
| `adversarial-security-analyst` | Not needed on this plan | No authentication, authorization, PII, secrets, or trust boundary. Cell content is caller-supplied, and the one adjacent concern — raw escape sequences in captured subprocess output — is already scoped as a measurement limitation, not a mitigation, by [D32](artifacts/decision-log.md#d32-alignment-assumes-content-free-of-escape-sequences) |
| `devops-engineer` | Not needed on this plan | No deployment, infrastructure, telemetry, feature flag, SLO or cost surface. The unit of delivery is a Python module in a library with one runtime dependency |
| `concurrency-analyst` | Not needed on this plan | No async paths, threads, shared mutable state or ordering constraints. Tables are immutable ([D1](artifacts/decision-log.md#d1-tables-are-built-once-and-never-mutated)) and rendering is a pure function of the table and the render context |
| `system-architect` | Not needed on this plan | Single package, no service topology, no bounded-context or data-ownership question |
| `user-experience-designer` | Not needed on this plan | No end-user interface. The API-ergonomics concern is real and was covered by `junior-developer`'s traps |
| `information-architect` | Not needed on this plan | Documentation integration is deferred wholesale by [D19](artifacts/decision-log.md#d19-documentation-integration-is-a-later-phase); the only docs change is one `automodule` entry picking up new classes |

## Implementation Approach

### Architecture and Integration Points

Four files change, and one of them is new.

| File | Change |
|---|---|
| `yuio/_table.py` (**new**, private) | The layout engine: chrome model, degradation ladder, width allocator, cell measurement, clip-and-pad primitive, junction encoding, line assembly |
| `yuio/string.py` | The public constructs `Table`, `Row`, `Column`, the ruler-weight enum, and their `__all__` entries. `Table.__colorized_str__` performs a deferred `import yuio._table` |
| `yuio/theme.py` | A private junction accessor over the existing `TableJunction` flags and the two 162-entry symbol tables, plus the four table color paths: `msg/text:table/heading`, `msg/text:table/cell`, `msg/decoration:table/ruler`, `msg/decoration:table/border` ([D-22](artifacts/implementation-decision-log.md#d-22-the-table-color-paths-and-oi-1-closed-without-waiting-on-the-theme-work)) |
| `yuio/io.py` | Alias entries and `__all__` entries mirroring the three new constructs ([D18](artifacts/decision-log.md#d18-tables-are-reachable-from-the-main-output-surface)) |

The split is not a preference. `yuio/string.py` is 4339 lines and `test/test_public_exports.py` asserts that every public module-level name appears in `__all__`, so a public `yuio/table.py` would add an export surface the spec does not ask for; a private module is not scanned. The deferred import is byte-for-byte the arrangement `Md.__colorized_str__` already uses at `yuio/string.py:3636` ([D-8](artifacts/implementation-decision-log.md#d-8-the-layout-engine-lives-in-a-private-module-behind-a-deferred-import)).

Nothing new is needed at the width seam. `ctx.str(value, width=…)`, `ColorizedString.wrap(w, break_long_words=False, overflow=…)` and a private pad already produce every behavior [T4](artifacts/feature-technical-notes.md#t4-width-sensitive-content-must-be-given-its-width) and [D28](artifacts/decision-log.md#d28-clipping-is-a-per-cell-guarantee-not-a-fallback-mode) require — verified case by case during round one (C22). The one primitive the table does own is clipping, because the shared wrapper's ellipsis path increments the line width by exactly one cell for the marker regardless of the marker's display width (`yuio/string.py`, `_add_ellipsis`, lines 1957–1976), and every other construct in the library depends on that path ([D-6](artifacts/implementation-decision-log.md#d-6-clipping-is-a-table-owned-primitive)).

On the theme side, the existing `TableJunction` `IntFlag` (`yuio/theme.py:1852`) and the two 162-entry symbol tables already encode the full four-edge space; what is missing is a way to reach them from a set of line weights. That accessor is added privately, mirroring the shape of `get_msg_decoration` but not its miss behavior ([D-9](artifacts/implementation-decision-log.md#d-9-the-theme-surface-is-minimal-and-the-junction-accessor-is-private)). The overflow indicator needs no new theme key — `Wrap` and `Hr` already resolve it through `get_msg_decoration("overflow")` (`yuio/string.py:3901`, `4059`) and the table uses the same key ([D-18](artifacts/implementation-decision-log.md#trivial-decisions)).

### Data Model and Persistence

There is no persistence, no schema and no migration. The data model is three immutable in-memory objects.

The three signatures are pinned ([D-20](artifacts/implementation-decision-log.md#d-20-the-full-public-signatures)):

```
Table(cells, /, *, headers=None, rows=None, columns=None,
      border=None, padding=None, width=None)
Row(*, color=None, ruler=None)
Column(*, color=None, ruler=None,
       width=None, min_width=None, max_width=None, no_wrap=False)
```

`cells` is a sequence of rows of printable content, where a bare string is one cell. `headers` is a sequence of printable content. `rows` and `columns` are sequences that may hold `None` and may be short. `border` is a weight or `None`; `padding` and `width` are integers or `None`; `color` is a resolved color or a color path. Every field defaults, so `Row()` and `Column()` are valid filler. All three classes are final and immutable.

Ruler weight is `TableWeight`, a string-valued enum with `NONE`, `LIGHT` and `STRONG`, following the `ListMarkerKind` precedent ([D-21](artifacts/implementation-decision-log.md#d-21-ruler-weight-is-a-string-valued-enum-not-an-integer)). It is an enum rather than an integer on `Hr`'s scale because `0` and `None` are both falsy, so an integer scale would make absent and inherit indistinguishable to any truthiness test — the defect [D-4](artifacts/implementation-decision-log.md#d-4-absent-is-a-weight-not-a-sentinel) exists to prevent.

`Column` carries four width fields because the specification commits to behavior for each: a stated width the budget overrides, a stated minimum exceeding a stated maximum, every column stated, and a column withdrawn from sharing ([D31](artifacts/decision-log.md#d31-a-stated-width-is-a-request-the-budget-overrides)). `headers=` is sugar that prepends one content row *and* one row description, so caller-supplied row descriptions stay matched to the rows the caller wrote ([D3](artifacts/decision-log.md#d3-headings-are-an-authoring-convenience-not-a-structural-concept)). The full committed shape and the reason it is recorded here rather than inherited are in [D-1](artifacts/implementation-decision-log.md#d-1-the-committed-public-api-shape).

Four properties of that model are decisions rather than mechanics:

- The grid is **copied at construction**, not stored by reference, so a caller mutating their own sequence afterwards changes nothing ([D26](artifacts/decision-log.md#d26-the-grid-is-captured-at-construction)). This is stronger than the nearest codebase precedent — the join constructs materialise the caller's iterable once on first render — and the extra strength is what stops a self-referential cell from being reachable.
- The two axis arguments keep the names the maintainer pinned, and a caller who passes row *data* to `rows=` gets an empty table rather than an error. The guard is the type system, not a runtime check ([D-2](artifacts/implementation-decision-log.md#d-2-the-two-axis-arguments-keep-their-committed-names)).
- A bare `str` where a row is expected type-checks, because `str` is both `Colorable` and `Sequence[Colorable]` (`yuio/string.py:435`). It means a **single-cell row** ([D-3](artifacts/implementation-decision-log.md#d-3-a-bare-string-supplied-where-a-row-is-expected-is-one-cell)).
- "Absent" is a member of the ruler-weight enum, so `None` keeps its package-wide meaning of inherit-from-theme and no sentinel is invented ([D-4](artifacts/implementation-decision-log.md#d-4-absent-is-a-weight-not-a-sentinel)). Description sequences are positional, may hold `None` for an undescribed row or column, and may be shorter than their axis ([D-5](artifacts/implementation-decision-log.md#d-5-description-sequences-are-positional-sparse-by-none-and-may-be-short)).

### Runtime Behavior

`Table.__colorized_str__(ctx)` is a pure function of the table and the render context. The pipeline, in order:

1. **Resolve the width.** The construction-time `width=` if given, else the render context's width, else `Theme.fallback_width` (`yuio/theme.py:814`, default 80) ([D15](artifacts/decision-log.md#d15-width-comes-from-the-render-context-with-a-construction-time-override), [D-19](artifacts/implementation-decision-log.md#trivial-decisions)).
2. **Compute chrome and apply the ladder.** Chrome is the border, the rulers actually drawn — suppressed rulers do not count — and two padding widths per column ([T1](artifacts/feature-technical-notes.md#t1-column-width-selection)). Where chrome alone exceeds the width, shed **column rulers, then the border, then padding**, and only then clip content. Row rulers are never shed, because a horizontal line consumes no width ([D36](artifacts/decision-log.md#d36-the-degradation-ladder-starts-at-column-rulers)).
3. **Measure each column.** Plain content is measured through the library's own wrapping with `break_long_words=False`, which is what makes the spec's identical-wrapping commitment true by construction and what floors a column at its longest unbreakable run. Width-sensitive content is rendered at **two bounded widths** — never at a sentinel, because an elastic cell will materialise whatever it is given ([D35](artifacts/decision-log.md#d35-width-sensitive-content-is-probed-at-two-bounded-widths), [T4](artifacts/feature-technical-notes.md#t4-width-sensitive-content-must-be-given-its-width)).
4. **Allocate.** Every column is reduced to an integer `(min, max)` pair plus its stated width and no-wrap flag, and the allocator is pure arithmetic over integers ([D-7](artifacts/implementation-decision-log.md#d-7-columns-are-normalised-to-a-min-max-pair-and-the-allocator-is-pure-arithmetic)). Limits are enforced *inside* the sharing loop by freezing on violation, never applied once before it; termination tests both the budget and the two stated conditions, plus a post-condition, because the all-stated case satisfies both stated conditions vacuously while still exceeding the budget ([T1](artifacts/feature-technical-notes.md#t1-column-width-selection), [D31](artifacts/decision-log.md#d31-a-stated-width-is-a-request-the-budget-overrides)); where narrowest forms do not fit, every competing column is reduced toward one cell by the same uniform share rather than one column starving the rest. Sharing is uniform and the remainder goes to the leftmost competing columns ([D33](artifacts/decision-log.md#d33-widths-are-whole-cells-and-the-remainder-is-deterministic)).
5. **Render each cell *at* its allocated width**, not render-then-wrap ([D27](artifacts/decision-log.md#d27-cells-are-rendered-at-a-width-not-wrapped-afterwards)), then clip-and-pad it to exactly that width with the table's own primitive, dropping a double-width character whole and padding back rather than leaving the line short ([D-6](artifacts/implementation-decision-log.md#d-6-clipping-is-a-table-owned-primitive)).
6. **Compose.** Row height is the tallest cell and short cells sit at the top ([D14](artifacts/decision-log.md#d14-cells-sit-at-the-top-of-a-tall-row)). Each junction is derived from the four edges meeting at it ([T2](artifacts/feature-technical-notes.md#t2-junction-appearance-is-derived-not-authored)). Where a row color and a column color cross, the row wins ([D29](artifacts/decision-log.md#d29-where-a-row-and-a-column-color-cross-the-rows-color-wins)).
7. **Mark the result no-wrap** and return it. Without the marking, the general output routine strips trailing padding and background color — a ten-cell three-line block comes back 7/9/1 through `io.info` ([D-14](artifacts/implementation-decision-log.md#d-14-the-rendered-table-is-emitted-as-a-no-wrap-block)).

An empty grid returns an empty `ColorizedString` — zero lines, not one blank line. That binds the table's own rendering only; what a general output routine then does with empty content is unchanged ([D-17](artifacts/implementation-decision-log.md#trivial-decisions), [D17](artifacts/decision-log.md#d17-an-empty-table-emits-nothing)).

No input path raises ([D30](artifacts/decision-log.md#d30-no-input-causes-a-failure)). Note that `ReprContext.str` catches every exception at `yuio/string.py:2771` and returns a red inverse error string, so this property is invisible to any test that merely calls it ([D-13](artifacts/implementation-decision-log.md#d-13-the-no-raise-property-is-asserted-below-the-render-context-catch-all)).

### External Interfaces

The only external interface is the Python API, and it is additive — no existing signature changes.

- `yuio.string`: `Table`, `Row`, `Column` and `TableWeight`, added to `__all__`.
- `yuio.io`: the same names re-exported with alias doc entries and `__all__` entries, matching how `md`, `rst`, `hl` and `hr` mirror their `yuio.string` counterparts ([D18](artifacts/decision-log.md#d18-tables-are-reachable-from-the-main-output-surface)).
- `yuio.theme`: no public addition in this version. The junction accessor is private, so shipping the feature does not re-open the decision that deleted the previous public accessor system in `0e08917` ([D-9](artifacts/implementation-decision-log.md#d-9-the-theme-surface-is-minimal-and-the-junction-accessor-is-private), spec Open item 2).
- `docs/source/internals/string.rst`: a bare `automodule`, so it picks up the new classes with no edit; the docstrings are the documentation.

Versioning posture: `Column` ships **without** an `align=` field, which is added as a keyword-only field one slice later ([D-16](artifacts/implementation-decision-log.md#d-16-the-alignment-layer-ships-after-the-public-surface)). That addition and the `Align.INFERRED` / `Align.DECIMAL` members in WU10 are both additive.

## Decomposition and Sequencing

The ordering principle: **the two units carrying the most risk depend on nothing but integers.** Chrome shedding and width allocation are where the central invariant is won or lost, and neither needs a theme, a color, a character, or a rendered string. They are built and property-tested first, in isolation, while every question the round-one gate flagged — theme color names, the number predicate, per-line versus block alignment — sits above them and unresolved ([D-15](artifacts/implementation-decision-log.md#d-15-the-integer-layers-ship-and-are-verified-first)).

**WU3 is independent of WU1, WU2, WU4 and WU5 and can be worked in parallel with any of them.** It is also the only unit that touches `yuio/theme.py`.

| # | Work Unit | Delivers | Depends On | Verification |
|---|-----------|----------|------------|--------------|
| 1 | Chrome model and degradation ladder | `yuio/_table.py`: chrome cost as a function of column count, padding, border and drawn rulers; the shed ladder in D36 order | — | Property test over (columns × padding × border × width) down to width 1: the surviving chrome cost never exceeds the width, the ladder rungs fire in order, and no rung recovers zero width ([D36](artifacts/decision-log.md#d36-the-degradation-ladder-starts-at-column-rulers)) |
| 2 | Width allocator | The pure-arithmetic sharing loop over `(min, max, stated, no_wrap)` integer tuples ([D-7](artifacts/implementation-decision-log.md#d-7-columns-are-normalised-to-a-min-max-pair-and-the-allocator-is-pure-arithmetic)) | 1 | Property test over integer inputs only: allocated total + chrome ≤ available at every input; no column below one cell; the all-columns-stated vacuous-exit case ([T1](artifacts/feature-technical-notes.md#t1-column-width-selection)); remainder lands leftmost; identical output on repeat |
| 3 | Theme junction surface | Ruler-weight enum, four-edge → `TableJunction` encoder, private accessor with a one-cell default, Unicode/ASCII selection | — (**parallel**) | The independent `unicodedata` oracle ([D-10](artifacts/implementation-decision-log.md#d-10-junctions-are-checked-against-an-independent-unicode-oracle)); every one of the 512 representable flag combinations returns exactly one cell; restoring the historical `0x03C` defect makes the oracle fail |
| 4 | Data model | `Table`, `Row`, `Column` in `yuio/string.py` — construction, grid copy, ragged padding, `headers=` sugar, argument validation posture. Not yet exported | — | Construction tests: grid copied not referenced ([D26](artifacts/decision-log.md#d26-the-grid-is-captured-at-construction)); ragged rows padded; surplus descriptions ignored; a bare string is one cell ([D-3](artifacts/implementation-decision-log.md#d-3-a-bare-string-supplied-where-a-row-is-expected-is-one-cell)); `None` holes and short sequences accepted ([D-5](artifacts/implementation-decision-log.md#d-5-description-sequences-are-positional-sparse-by-none-and-may-be-short)); data passed to `rows=` yields an empty table and is rejected by all three type checkers ([D-2](artifacts/implementation-decision-log.md#d-2-the-two-axis-arguments-keep-their-committed-names)) |
| 5 | Cell measurement and the clip primitive | Two bounded probes for width-sensitive content; the table-side clip-and-pad-to-exact-width primitive | 4 | Executed cases: a nineteen-cell no-wrap block asked to fit five; `nowrap("漢漢漢漢")` clipped at 4 pads back to exactly 4; a **multi-cell** themed overflow marker still yields exact width ([D-6](artifacts/implementation-decision-log.md#d-6-clipping-is-a-table-owned-primitive)); no probe is ever issued at a sentinel width ([D35](artifacts/decision-log.md#d35-width-sensitive-content-is-probed-at-two-bounded-widths)) |
| 6 | Layout and content rendering | End-to-end rendering with padding only — no rulers, no border. Row height, top placement, left padding, colors | 1, 2, 4, 5 | Width-equality property test across grids × widths ([D-12](artifacts/implementation-decision-log.md#d-12-the-width-property-test-asserts-equality-not-an-upper-bound)); empty and heading-only tables ([D-17](artifacts/implementation-decision-log.md#trivial-decisions)); explicit line breaks; nested `Table`, `Hl`, `Md` and `Hr` cells; no-raise asserted below the catch-all ([D-13](artifacts/implementation-decision-log.md#d-13-the-no-raise-property-is-asserted-below-the-render-context-catch-all)) |
| 7 | Rulers, border and junctions | The full-grid default appearance ([D24](artifacts/decision-log.md#d24-the-default-appearance-is-a-full-grid)), per-row and per-column rulers, per-table border override, plain-character substitution. **First point at which the spec's default rendering is correct** | 3, 6 | Junction oracle over small tables built to realise each four-edge combination ([T2](artifacts/feature-technical-notes.md#t2-junction-appearance-is-derived-not-authored)); width equality across ruler and border lines; ladder verified end-to-end from a comfortable width down to 1; a ruler on the last row or column is ignored ([D9](artifacts/decision-log.md#d9-a-ruler-belongs-to-the-item-before-it)) |
| 8 | Public surface and output integration | `__all__` entries in `yuio/string.py`; alias and `__all__` entries in `yuio/io.py`; the no-wrap marking on the rendered block. **Ship point** | 7 | `test/test_public_exports.py` passes; `io.info(Table(...))` preserves trailing padding and background color ([D-14](artifacts/implementation-decision-log.md#d-14-the-rendered-table-is-emitted-as-a-no-wrap-block)); all three type checkers pass; docstring examples execute under sybil |
| 9 | Alignment layer | `align=` on `Column` with left, right and centered; left remains the default ([D5](artifacts/decision-log.md#d5-alignment-choices-and-what-inference-means)) | 8 | Alignment applied per line, with a pre-laid-out block aligned as a unit ([D-25](artifacts/implementation-decision-log.md#d-25-alignment-applies-per-line-except-to-pre-laid-out-blocks)); a right-aligned nested table keeps its borders vertical; width equality unchanged |
| 10 | Inferred and decimal alignment | `Align.INFERRED` and `Align.DECIMAL`, the number predicate, and the decimal-aware column measurement ([D-26](artifacts/implementation-decision-log.md#d-26-the-number-predicate-defined-conservatively)) | 9 | The predicate over a labelled case table — signs, a leading or trailing point, and the excluded forms; a decimal column is wider than its longest line; heading-colored and empty cells excluded ([D-24](artifacts/implementation-decision-log.md#d-24-the-heading-exclusion-compares-the-stored-color-not-the-resolved-one)) |

Units 1–7 are internally verifiable but **not user-visible slices**: [D24](artifacts/decision-log.md#d24-the-default-appearance-is-a-full-grid) fixes the default appearance at a full grid, so a table without junctions would ship a default the spec forbids. The smallest viable shippable slice is WU1–WU8 together. WU9 and WU10 are genuinely additive and ship separately ([D-16](artifacts/implementation-decision-log.md#d-16-the-alignment-layer-ships-after-the-public-surface)). WU10 is its own unit rather than a variant inside WU9 because decimal alignment changes what a column measures, not just how a cell is placed — a decimal-aligned column needs the widest integer part plus the point plus the widest fractional part, which exceeds its longest line and so feeds [T1](artifacts/feature-technical-notes.md#t1-column-width-selection).

## RAID Log

### Risks

| ID | Risk | Likelihood | Severity | Blast Radius | Reversibility | Owner | Mitigation |
|----|------|------------|----------|--------------|---------------|-------|------------|
| R1 | Rebase friction: `string.py`, `theme.py` and `io.py` all changed within the last 90 days, four commits in the last week | High | Low | This feature only | Trivial | Maintainer | Land `yuio/_table.py` first; keep `string.py` edits confined to the three class definitions and `__all__`; keep `theme.py` edits confined to the accessor |
| R2 | An elastic cell measured at an unbounded or sentinel width materialises unbounded output — measured at 100,000,000 cells in 29 ms | Low (design-guarded) | High | Any caller rendering a table containing elastic content | N/A — prevented, not recovered | `software-architect` | Two bounded probes only ([D35](artifacts/decision-log.md#d35-width-sensitive-content-is-probed-at-two-bounded-widths)); a WU5 test asserting no probe exceeds the content budget |
| R3 | A themed multi-cell overflow marker silently breaks the width invariant on every clipped line, and test themes inherit the one-cell default so the suite cannot see it | Medium | High | Every table rendered under such a theme | Easy | `test-engineer` | Table-side clip primitive that measures the marker ([D-6](artifacts/implementation-decision-log.md#d-6-clipping-is-a-table-owned-primitive)); a test theme configured with a multi-cell marker in the WU5 and WU7 suites |
| R4 | The double family maps 81 four-edge combinations onto 46 characters, so 35 entries are unreviewed hand-authored approximations; fidelity to declared weights does not hold there | Medium | Low (this version) | Only reachable if the double family becomes selectable | Easy | `test-engineer` | One strong family is fixed for this version, so the double entries are off the shipping path; the oracle records them as substitutions rather than asserting exact match |
| R5 | `ReprContext.str` returns a red error string instead of raising (`yuio/string.py:2771`), so a broken renderer can pass a suite written the obvious way | High | Medium | Test confidence, not runtime | Easy | `test-engineer` | Assert below the catch-all ([D-13](artifacts/implementation-decision-log.md#d-13-the-no-raise-property-is-asserted-below-the-render-context-catch-all)) |

### Assumptions

| ID | Assumption | What Changes If Wrong | Verifier | Status |
|----|------------|-----------------------|----------|--------|
| A1 | The wrapping width-accounting defect is fixed and `0x03C` is `┏` on `main` | The spec's named blocking prerequisite returns and WU7 cannot be verified | Commit `18cb1eb`; verified by import in [artifacts/.discovery-notes.md](artifacts/.discovery-notes.md) | Verified |
| A2 | `ctx.str(value, width=…)`, `wrap(break_long_words=False, overflow=…)` and a private pad cover every behavior T4 and D28 require, with no new abstraction | WU5 grows a new seam and the width contract has to be re-derived | `software-architect`, C22 — checked case by case by execution | Verified |
| A3 | `Theme.get_color` will resolve a table color path with prefix inheritance once the names exist, as it does for messages, tasks and widgets | Colors need a second resolution mechanism | `yuio/theme.py` `get_color`; blocked on [OI-1](#open-items) for the names only | Open |
| A4 | Marking the rendered block no-wrap preserves trailing padding and background color through `io.info` | The invariant survives inside the table and is destroyed on the way out | `junior-developer` and `software-architect`, C14 — executed both ways | Verified |
| A5 | The no-wrap marking survives every intermediate construct a table can be nested inside — `Stack`, `Indent`, `Wrap`, another `Table` | Nested tables lose alignment even though each renders correctly | WU8 execution; carried as [OI-4](#open-items) | Runtime-only |

### Issues

| ID | Issue | Owner | Next Step |
|----|-------|-------|-----------|
| I1 | ~~D23's outcome named row rulers as the first shed rung~~ | — | **Closed.** [D23](artifacts/decision-log.md#d23-below-the-structural-minimum-chrome-is-shed-in-a-stated-order)'s outcome now carries the [D36](artifacts/decision-log.md#d36-the-degradation-ladder-starts-at-column-rulers) three-rung order and states why row rulers are never shed. W-2's verification asserts that order independently |
| I2 | Cross-references in the spec artifacts have drifted: [artifacts/team-findings.md](artifacts/team-findings.md) records F1–F47 while D5, D24, D34, D35 and D36 cite F48–F52; the spec Summary still counts 33 decisions, 32 recorded findings and 6 open items, against 36 decisions, citations through F52, and Open item 1 discharged | Maintainer | Reconcile the counts and add the five missing finding entries. Does not block implementation — every cited decision resolves; only the finding IDs dangle |
| I3 | [T4](artifacts/feature-technical-notes.md#t4-width-sensitive-content-must-be-given-its-width)'s characterisation of the two-probe result reads inverted: *rigid* content is what yields the same value twice, while fully elastic content returns each probe width and so yields a different pair. The load-bearing rule — two bounded probes, never a sentinel — is unaffected (C35) | `software-architect` | Fix the concrete narrow-probe width during WU5 against a rigid case and an elastic case, and correct T4's wording to match what is built |

### Dependencies

| ID | Dependency | Owner | Status |
|----|------------|-------|--------|
| Dep1 | Theme color path names for table headings, cells, rulers and borders (spec Open item 3) | Maintainer / in-flight theme work | Open — blocks the D21 heading exclusion only, which lives inside the deferred inferred alignment. Does not block WU1–WU9 |
| Dep2 | ~~A predicate for "renders as a number"~~ | — | **Closed** in round three ([D-26](artifacts/implementation-decision-log.md#d-26-the-number-predicate-defined-conservatively)). `Align.INFERRED` and `Align.DECIMAL` are scheduled as WU10 |
| Dep3 | Whether the junction accessor becomes public (spec Open item 2) | Maintainer | Deferred for this version by [D-9](artifacts/implementation-decision-log.md#d-9-the-theme-surface-is-minimal-and-the-junction-accessor-is-private); a public accessor re-opens the decision that deleted the previous system in `0e08917` |

## Testing Strategy

Sourced from `test-engineer` (C15, C16, C21, C23) and `junior-developer` (C12, C13, C17, C24, C26, C27), both of whom verified their claims by executing the library against `main`.

**Observable behaviors to test.**

- **The width invariant, as an equality.** Every line of a rendered table has the same display width, and that width never exceeds the width given. The repository's established property shape, `test_wrap_never_exceeds_width` (`test/test_string.py:2815`), asserts `≤ width` and therefore passes on a short line — which is exactly the double-width clipping defect C13 measured. The table's property test asserts equality ([D-12](artifacts/implementation-decision-log.md#d-12-the-width-property-test-asserts-equality-not-an-upper-bound)).
- **No input raises**, asserted through a path that does not install `ReprContext.str`'s catch-all ([D-13](artifacts/implementation-decision-log.md#d-13-the-no-raise-property-is-asserted-below-the-render-context-catch-all)).
- **Determinism**: the same table rendered twice is identical, and rendering at one width then another matches the reverse order ([D1](artifacts/decision-log.md#d1-tables-are-built-once-and-never-mutated)).
- **Junction fidelity** against a mapping stated independently of the lookup under test ([D-10](artifacts/implementation-decision-log.md#d-10-junctions-are-checked-against-an-independent-unicode-oracle)) — the only check that would have caught the historical `0x03C` defect, and the only one that can support the claim that no combination produces an inconsistent corner.
- **Accessor totality**: every representable `TableJunction` combination returns exactly one cell. 350 of 512 are absent from the tables, and the sibling accessor `get_msg_decoration` returns `""` on a miss (`test/test_theme.py:349–352` asserts it), so inheriting that behavior would silently break the invariant ([D-9](artifacts/implementation-decision-log.md#d-9-the-theme-surface-is-minimal-and-the-junction-accessor-is-private)).
- **Allocator properties over integers**, with no rendering involved — this is the point of normalising to `(min, max)` pairs, and it makes the central invariant verifiable before a single character is drawn ([D-7](artifacts/implementation-decision-log.md#d-7-columns-are-normalised-to-a-min-max-pair-and-the-allocator-is-pure-arithmetic)).

**Test doubles posture.** None. This is in-process rendering with no I/O, no clock and no network. The existing fixtures in `test/conftest.py` supply everything: `width`/`height` (20/5), `theme`, `ctx`, `rc`. `RcCompare` **raises** on rows of unequal display width rather than diffing, which makes it an assertion of the invariant rather than a comparison helper — reuse it deliberately. One purpose-built test theme is needed, configured with a multi-cell overflow marker, because the default themes all carry the one-cell marker that hides R3.

**Edge cases requiring coverage.** The spec's edge-case table in full, plus the cases round one added: clipping across a double-width character pads back to exactly the column width (C13); a multi-cell overflow marker (C12); a column whose content width is smaller than the marker drops the marker rather than overflowing; a bare-string row (C24); row description holes and short sequences (C26); data passed to `rows=` (C27); the vacuous-inference case where no cell counts (C10, deferred with inferred alignment); a heading-only table and an all-empty column; a table nested in a table; a cell containing `Hr`, `Hl` or `Md`; and every width from a comfortable one down to 1.

**Test levels.**

- *Unit* — `yuio/_table.py` internals: chrome model, ladder, allocator, junction encoder, clip primitive. Integer and string inputs, no render context.
- *Integration* — `Table.__colorized_str__(ctx)` through the `ctx` fixture: full rendering, all edge cases, the width-equality property.
- *End-to-end* — `io.info(Table(...))` through the `rc` fixture: the no-wrap marking, trailing padding and background color survival ([D-14](artifacts/implementation-decision-log.md#d-14-the-rendered-table-is-emitted-as-a-no-wrap-block)).

**No golden files** are added for this feature ([D-11](artifacts/implementation-decision-log.md#d-11-no-golden-files-for-this-feature)).

## Definition of Done

- [ ] Every line of every rendered table has the same display width, asserted as an equality across a property corpus of grids × widths × configurations down to width 1 ([D-12](artifacts/implementation-decision-log.md#d-12-the-width-property-test-asserts-equality-not-an-upper-bound))
- [ ] No input raises, asserted below `ReprContext.str`'s catch-all ([D-13](artifacts/implementation-decision-log.md#d-13-the-no-raise-property-is-asserted-below-the-render-context-catch-all))
- [ ] Render-twice and width-order determinism hold ([D1](artifacts/decision-log.md#d1-tables-are-built-once-and-never-mutated))
- [ ] Chrome sheds in the column-rulers → border → padding order and the table stays rectangular and within width at every stage ([D36](artifacts/decision-log.md#d36-the-degradation-ladder-starts-at-column-rulers))
- [ ] Every junction matches the independent `unicodedata` oracle, and restoring the historical `0x03C` defect fails it ([D-10](artifacts/implementation-decision-log.md#d-10-junctions-are-checked-against-an-independent-unicode-oracle))
- [ ] The junction accessor returns exactly one cell for all 512 representable combinations ([D-9](artifacts/implementation-decision-log.md#d-9-the-theme-surface-is-minimal-and-the-junction-accessor-is-private))
- [ ] An empty table renders zero lines; naming columns on an empty grid renders the heading row ([D-17](artifacts/implementation-decision-log.md#trivial-decisions))
- [ ] A table printed through `io.info` keeps its trailing padding and background color ([D-14](artifacts/implementation-decision-log.md#d-14-the-rendered-table-is-emitted-as-a-no-wrap-block))
- [ ] `Table`, `Row`, `Column` and the weight enum are in `yuio.string.__all__` and mirrored in `yuio.io`; `test/test_public_exports.py` passes
- [ ] `poe test`, `poe lint`, `tox -e type-pyright`, `tox -e type-ty` and `tox -e type-pyrefly` all pass; docstring examples execute under sybil on 3.14
- [ ] No golden file is added under `test/regression_data/` for this feature ([D-11](artifacts/implementation-decision-log.md#d-11-no-golden-files-for-this-feature))
- [ ] A comment self-review pass is done per `CLAUDE.md` comment etiquette — in particular, **no `D-N`, `D#`, `T#`, `F#` or `C#` reference appears in any code comment**, since those are transient planning IDs
- [ ] Post-ship owner recorded: the repository maintainer (`CONTRIBUTING.md` names no other owner)

## Specialist Handoffs for Implementation

- **`test-engineer`** — dispatch twice: at **WU1/WU2** for the integer property-test shapes, needing [T1](artifacts/feature-technical-notes.md#t1-column-width-selection)'s three load-bearing properties and [D-7](artifacts/implementation-decision-log.md#d-7-columns-are-normalised-to-a-min-max-pair-and-the-allocator-is-pure-arithmetic); and at **WU3** for the junction oracle, needing the `TableJunction` encoding at `yuio/theme.py:1852` and [T2](artifacts/feature-technical-notes.md#t2-junction-appearance-is-derived-not-authored).
- **`software-architect`** — dispatch at **WU5** to fix the concrete narrow-probe width and settle [I3](#issues), needing [T4](artifacts/feature-technical-notes.md#t4-width-sensitive-content-must-be-given-its-width), [D35](artifacts/decision-log.md#d35-width-sensitive-content-is-probed-at-two-bounded-widths) and a rigid-versus-elastic case pair.
- **`edge-case-explorer`** — dispatch at **WU7**, needing the spec's edge-case table plus R3's multi-cell-marker theme, to inventory the degradation ladder and clipping boundaries before the ship point.
- **`junior-developer`** — dispatch at **WU8** for an API-usability stress test of the shipped surface, needing [D-1](artifacts/implementation-decision-log.md#d-1-the-committed-public-api-shape) through [D-5](artifacts/implementation-decision-log.md#d-5-description-sequences-are-positional-sparse-by-none-and-may-be-short). Their four round-one traps are the baseline to re-run against the real API.
- **`adversarial-validator`** — optional, dispatch before WU8 ships if the invariant property tests find nothing, needing this plan and the WU1–WU7 test suite. An invariant this strong finding zero counterexamples is itself worth a second look.

## Deferred (YAGNI)

### Table-level ruler default

- **Why deferred:** Evidence test failed. Its only support was the sentence in [D24](artifacts/decision-log.md#d24-the-default-appearance-is-a-full-grid)'s rationale claiming "both cheaper defaults remain one argument away" — which review disproved and which has been struck. Per-row and per-column rulers plus `border=` express every described layout.
- **Reopen when:** a caller describes a layout that per-row and per-column rulers cannot express.
- **Source:** R1, `junior-developer` (C8).

### Reviewing the 35 double-family junction approximations

- **Why deferred:** Evidence test failed for *this version*. One strong family is fixed, so the double-family entries are off the shipping path and no rendered output depends on them.
- **Reopen when:** the strong family becomes selectable per theme or per table.
- **Source:** R1, `junior-developer` (C17).

### A restored managed-attribute theme dict with per-junction overrides

- **Why deferred:** Named anti-pattern — machinery supporting a capability the specification explicitly rejects. [D6](artifacts/decision-log.md#d6-border-appearance-is-described-by-line-weights-not-by-glyphs) rejects per-junction overrides on the ground that the override path reintroduces exactly the inconsistency derivation prevents.
- **Reopen when:** [D6](artifacts/decision-log.md#d6-border-appearance-is-described-by-line-weights-not-by-glyphs) is reversed.
- **Source:** R1, `software-architect` and `junior-developer` (C20).

### `ReprContext.get_table_symbol`

- **Why deferred:** Named anti-pattern — single-caller abstraction. The layout engine is the only consumer and can reach the theme directly.
- **Reopen when:** a second construct needs junction characters.
- **Source:** R1, `software-architect` (C20).

### A `Border` value object

- **Why deferred:** Simpler-version test. A weight-or-none satisfies the same evidence, and [D-4](artifacts/implementation-decision-log.md#d-4-absent-is-a-weight-not-a-sentinel) already gives "absent" a spelling in the weight enum.
- **Reopen when:** the border needs to carry something a weight cannot express — a per-edge weight, or a color distinct from the ruler color.
- **Source:** R2, `project-manager` YAGNI gate.

### `Align.INFERRED` and `Align.DECIMAL`

- **Why deferred:** ~~Evidence test failed on a hard dependency~~ — **no longer deferred.** The dependency was spec Open item 4, which left "renders as a number" undefined and had no predicate anywhere in the package to inherit. The maintainer defined it conservatively in round three ([D-26](artifacts/implementation-decision-log.md#d-26-the-number-predicate-defined-conservatively)), so the reopening trigger has fired and both members are scheduled as WU10, after the alignment layer. They remain additive.
- **Reopening trigger:** fired.

### A `weights=` parameter on the allocator, in any form

- **Why deferred:** [T1](artifacts/feature-technical-notes.md#t1-column-width-selection) forbids it explicitly — "**not built in any form**, not even as an unexposed parameter". Uniform, proportional and caller-weighted sharing are the same loop with a different weight, and building the parameter unexposed is the configuration-knob-no-caller-sets anti-pattern.
- **Reopen when:** a caller needs one column to grow faster than another.
- **Source:** Spec Deferred table; re-affirmed at the R2 YAGNI gate.

### Public clip and pad methods on `ColorizedString`

- **Why deferred:** Named anti-pattern — single-caller public surface. The table is the only consumer, and a public method is a compatibility commitment.
- **Reopen when:** a second construct needs exact-width clipping.
- **Source:** R2, `project-manager` YAGNI gate.

### Fixing clipping in the shared wrapper instead of the table

- **Why deferred:** Simpler-version test — the table-side primitive satisfies the same evidence at a fraction of the blast radius. `_add_ellipsis` hard-codes a one-cell marker and is used by every other construct in the library, so changing it changes behavior for callers with no interest in tables. Recorded as the rejected alternative on [D-6](artifacts/implementation-decision-log.md#d-6-clipping-is-a-table-owned-primitive).
- **Reopen when:** a second construct needs a multi-cell overflow marker, or the wrapper's short-line-on-double-width behavior is reported as a defect in its own right.
- **Source:** R1, `junior-developer` (C12, C13).

### A golden-file directory for `test_string`

- **Why deferred:** Evidence test failed twice over. No `test_string` golden directory exists, so this would establish a new pattern for the module; the serialiser joins lines with newlines and therefore collides zero lines with one empty line, which is precisely [D17](artifacts/decision-log.md#d17-an-empty-table-emits-nothing)'s case; and a golden blesses the implementation's own faults — the same argument [T2](artifacts/feature-technical-notes.md#t2-junction-appearance-is-derived-not-authored) makes against checking junctions with the implementation's lookup.
- **Reopen when:** the serialiser distinguishes zero lines from one empty line **and** an independent oracle exists for whatever the golden would pin.
- **Source:** R1, `test-engineer` and `junior-developer` (C23).

### A public `yuio/table.py`

- **Why deferred:** Evidence test failed. [D18](artifacts/decision-log.md#d18-tables-are-reachable-from-the-main-output-surface) requires reachability from `yuio.string` and `yuio.io` under the same name; a third public module adds an import path nobody asked for and an export surface `test_public_exports.py` would then police.
- **Reopen when:** the table surface outgrows what `string.py` can carry — measured by the file, not by preference.
- **Source:** R1, `software-architect` (C19).

### Splitting the renderer into separate layout and drawing objects

- **Why deferred:** Named anti-pattern — abstraction ahead of a third concrete use. One renderer exists and the pipeline is a straight line.
- **Reopen when:** a second output form needs the same layout — most plausibly the document renderer, which [D19](artifacts/decision-log.md#d19-documentation-integration-is-a-later-phase) defers wholesale.
- **Source:** R2, `project-manager` YAGNI gate.

### A protocol for content to report its own structural minimum

- **Why deferred:** Named anti-pattern — single-implementation interface. Already rejected at spec stage on [D35](artifacts/decision-log.md#d35-width-sensitive-content-is-probed-at-two-bounded-widths); the two bounded probes obtain the same information through the seam that already exists.
- **Reopen when:** a second construct outside this feature needs to report a structural minimum.
- **Source:** R1, `software-architect` (C3); rejected alternative on [D35](artifacts/decision-log.md#d35-width-sensitive-content-is-probed-at-two-bounded-widths).

### Performance testing of the sizing loop

- **Why deferred:** Evidence test failed. No benchmark or performance harness exists in the repository, so any performance claim would be unevidenced, and no measured metric or incident motivates one. The one measured performance fact — 100,000,000 cells in 29 ms from a sentinel probe — is handled as a correctness constraint (R2), not a performance target.
- **Reopen when:** a caller reports a slow render with a reproducible table, or a benchmark harness lands for other reasons.
- **Source:** [artifacts/.discovery-notes.md](artifacts/.discovery-notes.md), Gaps.

### Self-referential cell guards

- **Why deferred:** Evidence test failed — two independent guards already exist. [D26](artifacts/decision-log.md#d26-the-grid-is-captured-at-construction)'s construction-time copy makes a self-referential cell unreachable, and `ReprContext._print_nested` already tracks seen objects and enforces `max_depth` (`yuio/string.py:2783`).
- **Reopen when:** a recursion path is demonstrated that both guards miss.
- **Source:** R2, `project-manager` YAGNI gate.

## Open Items

**None.** All seven closed in round three — four by decision, one by execution, and two by confirming a choice the plan had already made.

| # | Was | Closed by |
|---|---|---|
| OI-1 | Theme color names unknown, so the heading-exclusion rule could catch all cells or none | The four paths are named ([D-22](artifacts/implementation-decision-log.md#d-22-the-table-color-paths-and-oi-1-closed-without-waiting-on-the-theme-work)), and the blocking half is closed independently of the theme work by comparing the color **as stored** rather than as resolved ([D-24](artifacts/implementation-decision-log.md#d-24-the-heading-exclusion-compares-the-stored-color-not-the-resolved-one)) |
| OI-2 | The number predicate was undefined | Defined conservatively — sign, ASCII digits, at most one point, nothing else — with the decimal column-width rule recorded alongside it ([D-26](artifacts/implementation-decision-log.md#d-26-the-number-predicate-defined-conservatively)) |
| OI-3 | Whether the junction accessor is public | Confirmed private ([D-23](artifacts/implementation-decision-log.md#trivial-decisions)), which leaves the previously-deleted public accessor decision available rather than pre-empting it |
| OI-4 | Whether the no-wrap marking survives nesting | **Executed.** A ten-cell three-line block stays rectangular through `Stack`, `Indent` and `Wrap`; `Indent` widens it to twelve rather than folding it ([D-28](artifacts/implementation-decision-log.md#trivial-decisions)) |
| OI-5 | Alignment per line or per block | Per line, except that a pre-laid-out block is aligned as a unit ([D-25](artifacts/implementation-decision-log.md#d-25-alignment-applies-per-line-except-to-pre-laid-out-blocks)) |
| OI-6 | Padding had no stated bound | Clamped at zero, no upper bound; the ladder handles large values and raising is forbidden ([D-27](artifacts/implementation-decision-log.md#trivial-decisions)) |
| OI-7 | The weight vocabularies collide with `Hr`'s numbering | A documentation obligation, discharged in WU3 and WU8. [D-21](artifacts/implementation-decision-log.md#d-21-ruler-weight-is-a-string-valued-enum-not-an-integer) makes the distinction visible to the type checkers, so the docstrings explain rather than enforce ([D-29](artifacts/implementation-decision-log.md#trivial-decisions)) |

Two assumptions remain recorded in the RAID log rather than as open items: the theme color-path resolution (A3), now non-blocking because [D-24](artifacts/implementation-decision-log.md#d-24-the-heading-exclusion-compares-the-stored-color-not-the-resolved-one) removed its dependency, and the render-count cost of two measurement probes plus a final render per cell, which cannot be evidenced in-repo because there is no benchmark harness.

## Summary

- **Outcome delivered:** a lazily-rendered fixed-width table construct in `yuio.string`, mirrored from `yuio.io`, whose every rendered line is exactly as wide as every other and never wider than the width it was given.
- **Team size:** 4 specialists — see [artifacts/implementation-iteration-history.md](artifacts/implementation-iteration-history.md)
- **Rounds of facilitation:** 3 — see [artifacts/implementation-iteration-history.md](artifacts/implementation-iteration-history.md)
- **Decisions committed:** 30 — see [artifacts/implementation-decision-log.md](artifacts/implementation-decision-log.md)
- **Decisions settled by evidence:** 20 — see [artifacts/implementation-decision-log.md](artifacts/implementation-decision-log.md)
- **Decisions settled by junior-developer reframing:** 1 — see [artifacts/implementation-decision-log.md](artifacts/implementation-decision-log.md)
- **Decisions settled by user input:** 9 — see [artifacts/implementation-decision-log.md](artifacts/implementation-decision-log.md)
- **Rejected alternatives recorded:** 49 — see [artifacts/implementation-decision-log.md](artifacts/implementation-decision-log.md)
- **Open items remaining:** 0 — all seven closed in round three
- **Recommendation:** **Ship as planned.** Execute WU1–WU8 as the first slice, then WU9 and WU10. Nothing is gated on an open item.
