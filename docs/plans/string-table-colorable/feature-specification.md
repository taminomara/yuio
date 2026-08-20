# Feature Specification: Table rendering for lazily-formatted strings

## Terms

Five words do load-bearing work below and two of them already mean something else in this project.

- **Ruler** — a line drawn *between* two rows or two columns, horizontal or vertical. This is a distinct concept from the standalone horizontal rule the library already draws, and the two use different weight vocabularies ([D25](artifacts/decision-log.md#d25-table-rulers-are-separate-vocabulary-from-the-existing-horizontal-rule)).
- **Border** — the line drawn around the outside of the whole table. Configured separately from rulers.
- **Weight** — how heavy a ruler or border line is: absent, light, or strong. A table picks one strong family, either heavy or double, because the character repertoire defines no junction where those two meet ([T2](artifacts/feature-technical-notes.md#t2-junction-appearance-is-derived-not-authored)).
- **Heading color** — the color a caller applies to a row or column to mark it as a heading. There is no heading concept beyond this color and a ruler ([D3](artifacts/decision-log.md#d3-headings-are-an-authoring-convenience-not-a-structural-concept)).
- **Chrome** — everything that consumes width but is not cell content: the outer border, the rulers between columns, and the padding inside every cell.

## Outcome

A caller describes a table once and prints it, and gets back a fixed-width text table that fits the terminal it lands in. Column widths are chosen from the content; cells that need more room wrap; the table never exceeds the width it was given.

The table is built up front and rendered later ([D1](artifacts/decision-log.md#d1-tables-are-built-once-and-never-mutated)). Nothing about the output is decided at build time — the same table prints correctly into a wide terminal, a narrow one, a file, and a terminal that cannot draw line-drawing characters, because every layout choice is made at render time.

**The invariant this feature exists to keep:** every line of a rendered table has exactly the same display width, and that width never exceeds the width the table was given. This holds for content lines, ruler lines, and border lines alike, under every input, at every width down to the point where the table degrades ([D23](artifacts/decision-log.md#d23-below-the-structural-minimum-chrome-is-shed-in-a-stated-order)). Alignment is the entire value of a table, so a violation of this invariant is a defect and not a cosmetic difference.

## Actors and triggers

**The calling program** builds a table from data it already has and passes it to any output routine that accepts lazily-formatted content.

**A theme** supplies the default border and ruler weights, the colors, the overflow indicator, and the plain-character substitutes used where line-drawing characters are unavailable ([D7](artifacts/decision-log.md#d7-border-appearance-comes-from-the-theme-with-a-per-table-override)).

There is no interactive trigger and no user-facing control surface.

## Primary flow

1. The caller constructs a table from a grid of content, where each piece of content is anything the library already knows how to print. The grid is captured at construction; later changes by the caller to the sequence they passed do not affect what renders ([D26](artifacts/decision-log.md#d26-the-grid-is-captured-at-construction)).
2. The caller optionally names the columns; optionally describes each column's alignment, width limits, color, and the ruler after it; and optionally describes each row's color and the ruler after it ([D2](artifacts/decision-log.md#d2-the-grid-holds-content-only-and-the-two-axes-are-described-separately)). A per-table border override is also available, including turning the border off entirely ([D7](artifacts/decision-log.md#d7-border-appearance-comes-from-the-theme-with-a-per-table-override)).
3. When rendered, the table is told the width available to it — by default the width of whatever it is printing into ([D15](artifacts/decision-log.md#d15-width-comes-from-the-render-context-with-a-construction-time-override)).
4. Chrome is subtracted from that width first. What remains is the content budget, and only content competes for it ([D22](artifacts/decision-log.md#d22-a-stated-column-width-measures-content-cells-only)).
5. Each column is sized between two bounds: the narrowest it can be without a cell overflowing it, and the widest it would be if nothing wrapped. Columns with a stated width or marked not to wrap take their stated size and do not compete. Of the rest, columns that want less than their share get what they want, and what they do not use goes to the columns that want more ([T1](artifacts/feature-technical-notes.md#t1-column-width-selection)). No column is ever narrower than one cell.
6. Every cell is rendered *at* its column's width rather than rendered and then wrapped, so content that lays itself out — another table, a highlighted snippet, formatted text — is given its width and honors it ([D27](artifacts/decision-log.md#d27-cells-are-rendered-at-a-width-not-wrapped-afterwards), [T4](artifacts/feature-technical-notes.md#t4-width-sensitive-content-must-be-given-its-width)).
7. Any cell still wider than its column is clipped to exactly its column's width and marked with the theme's overflow indicator. This is a per-cell guarantee that holds in every table, not a mode the table enters only when space runs out ([D28](artifacts/decision-log.md#d28-clipping-is-a-per-cell-guarantee-not-a-fallback-mode)).
8. A row is as tall as its tallest cell; shorter cells in that row sit at the top ([D14](artifacts/decision-log.md#d14-cells-sit-at-the-top-of-a-tall-row)).
9. Rulers and the border are drawn, with each junction taking the form matching the lines actually meeting there ([T2](artifacts/feature-technical-notes.md#t2-junction-appearance-is-derived-not-authored)).

## Alternate flows and states

**No configuration at all.** Passing only the grid draws a full grid: an outer border, a ruler between every pair of columns, and a ruler between every pair of rows ([D24](artifacts/decision-log.md#d24-the-default-appearance-is-a-full-grid)). Every column aligns left and carries no width limits ([D5](artifacts/decision-log.md#d5-alignment-choices-and-what-inference-means)).

**Column names given.** Naming the columns prepends one content row *and* one row description, so any row descriptions the caller supplied stay matched to the rows the caller wrote — nothing shifts ([D3](artifacts/decision-log.md#d3-headings-are-an-authoring-convenience-not-a-structural-concept)). The prepended description carries the heading color and a ruler. Because names form a row, naming more columns than the content has widens the table; supplying more column *descriptions* than there are columns does not ([D16](artifacts/decision-log.md#d16-ragged-rows-are-padded-not-rejected)).

**Several heading rows, or a heading column.** Written as ordinary rows and columns carrying the heading color and a ruler. There is no separate concept and no limit on how many ([D3](artifacts/decision-log.md#d3-headings-are-an-authoring-convenience-not-a-structural-concept)).

**A divider partway down.** A ruler belongs to the item *before* it, so a divider above a totals row is declared on the row above that totals row — not on the totals row itself, whose ruler would fall outside the table and is ignored ([D9](artifacts/decision-log.md#d9-a-ruler-belongs-to-the-item-before-it)).

**Columns grouped visually.** Any column may set the ruler after it to absent, so two columns read as one group. Suppressed rulers return their width to the content budget.

**Content narrower than the space available.** Columns take their natural widths and the table is narrower than the space given. It does not stretch.

**A row and a column both carry a color.** Where they cross, the row's color wins ([D29](artifacts/decision-log.md#d29-where-a-row-and-a-column-color-cross-the-rows-color-wins)).

**The terminal cannot draw line-drawing characters.** The same structure is drawn with plain substitutes, chosen by the theme. Substitutes are one cell wide, so line count and every line's width are unchanged; only weight distinctions are lost ([D6](artifacts/decision-log.md#d6-border-appearance-is-described-by-line-weights-not-by-glyphs)).

**Output is not going to a terminal.** The table renders at the theme's fallback width, as other width-sensitive content already does.

**The same table rendered twice.** Identical output, and rendering into one width then another gives the same results as the reverse order ([D1](artifacts/decision-log.md#d1-tables-are-built-once-and-never-mutated)).

## Edge cases and failure modes

Nothing in this table raises. Every degenerate input degrades to a rendered result ([D30](artifacts/decision-log.md#d30-no-input-causes-a-failure)).

| Situation | Behavior |
|---|---|
| Chrome alone exceeds the available width | Chrome is shed in a stated order — column rulers, then the border, then padding — and only then is content clipped. Row rulers are not shed, because a horizontal line consumes no width ([D36](artifacts/decision-log.md#d36-the-degradation-ladder-starts-at-column-rulers)) Every stage stays rectangular and within the width ([D23](artifacts/decision-log.md#d23-below-the-structural-minimum-chrome-is-shed-in-a-stated-order)) |
| A cell is wider than its column, at any width | Clipped to exactly the column width and marked with the overflow indicator ([D28](artifacts/decision-log.md#d28-clipping-is-a-per-cell-guarantee-not-a-fallback-mode)) |
| A column's content width is smaller than the overflow indicator | The indicator is dropped rather than overflowing; the cell is clipped silently. No column is narrower than one cell |
| Clipping would cut a double-width character in half | The character is dropped whole and the cell is padded back to exactly its column width |
| A stated column width exceeds the whole content budget | The stated width is a request, not a guarantee. The budget wins and the column is clipped to fit ([D31](artifacts/decision-log.md#d31-a-stated-width-is-a-request-the-budget-overrides)) |
| A stated column width is narrower than the column's longest unbreakable content | The stated width wins and the content is clipped ([D31](artifacts/decision-log.md#d31-a-stated-width-is-a-request-the-budget-overrides)) |
| Every column has a stated width and their sum differs from the budget | Surplus is left unspent and the table is narrower than its budget; a shortfall clips ([D31](artifacts/decision-log.md#d31-a-stated-width-is-a-request-the-budget-overrides)) |
| A stated minimum exceeds a stated maximum | The minimum wins |
| Rows have differing numbers of cells | Short rows are padded with empty cells; the table has as many columns as the longest row ([D16](artifacts/decision-log.md#d16-ragged-rows-are-padded-not-rejected)) |
| Every cell in a column is empty | The column is one cell wide, not zero |
| The grid is empty, has no columns, or has only empty rows | The table renders to nothing at all — not a blank line. This binds the table's own rendering; passing an empty table to a general output routine then does whatever that routine already does with empty content ([D17](artifacts/decision-log.md#d17-an-empty-table-emits-nothing)) |
| The grid is empty but columns are named | The names make it non-empty; the heading row renders ([D17](artifacts/decision-log.md#d17-an-empty-table-emits-nothing)) |
| More column or row descriptions than there are columns or rows | Extra descriptions are ignored |
| A cell's content contains explicit line breaks | Honored; the row grows taller. A trailing line break yields a trailing blank line across that row |
| A cell contains characters occupying two columns, or combining with their neighbors | Widths are measured in terminal cells, so alignment holds |
| A cell contains raw escape sequences, or emoji built from joined sequences | Alignment is **not** guaranteed. Content is assumed free of escape sequences, and the width measurement does not resolve joined emoji ([D32](artifacts/decision-log.md#d32-alignment-assumes-content-free-of-escape-sequences)) |
| A column is named with a single long word | The column never shrinks below that word unless the budget forces clipping ([T3](artifacts/feature-technical-notes.md#t3-what-keeps-a-single-word-heading-from-wrapping)) |
| A column holds content with no interior break point — wide-script text, a URL, a path, a hash | The column floors at that content's full width and clips below it rather than wrapping. The table never breaks a word mid-way; that wide-script text has no break point is a limitation of the shared wrapping primitive and is out of scope here ([D34](artifacts/decision-log.md#d34-wide-script-wrapping-is-a-wrapper-concern-not-a-table-concern)) |
| A column mixes numeric and non-numeric cells | Under inferred alignment the column falls back to left. Cells carrying the heading color and empty padding cells are ignored when deciding ([D21](artifacts/decision-log.md#d21-inference-ignores-heading-colored-and-empty-cells)) |
| A cell contains a table | It is given its column's width and renders within it ([D27](artifacts/decision-log.md#d27-cells-are-rendered-at-a-width-not-wrapped-afterwards)) |
| Sharing the budget leaves a remainder | Widths are whole cells; the remainder goes to the leftmost competing columns, deterministically ([D33](artifacts/decision-log.md#d33-widths-are-whole-cells-and-the-remainder-is-deterministic)) |

## User interactions

Not applicable. This feature has no interactive surface.

## Coordinations

**With the theme.** Default border and ruler weights, the heading and cell colors, the overflow indicator, the fallback width, and the plain-character substitutes. A table may override the border for one construction but never the theme's character choices ([D7](artifacts/decision-log.md#d7-border-appearance-comes-from-the-theme-with-a-per-table-override)).

**With the existing output routines.** A table is accepted by output routines that accept a multi-line block, and is reachable under the same name from both the string-building surface and the main output surface ([D18](artifacts/decision-log.md#d18-tables-are-reachable-from-the-main-output-surface)). Single-line surfaces such as prompts and status lines are out of scope.

**With text measurement and wrapping.** A table wraps text identically to the library's standalone wrapping of the same content at the same content width.

## Out of scope

- **Tables in documentation** ([D19](artifacts/decision-log.md#d19-documentation-integration-is-a-later-phase)).
- **Cells spanning several columns or rows** ([D11](artifacts/decision-log.md#d11-spanning-cells-are-deferred)).
- **Right-to-left and bidirectional text.**
- **Interactive tables** — scrolling, selection, sorting.
- **Pagination.** Height is unbounded; a table taller than the terminal is not split.
- **Single-line output surfaces.**

## Deferred (YAGNI)

| Item | Gate failed | Reopening trigger |
|---|---|---|
| Cells spanning several columns or rows | Evidence — no described need, and the researched rule rests on one unreplicated implementation | Grouped headings where repeating the label is judged unacceptable |
| Per-cell border overrides | Evidence — no surveyed library offers it, and neighbors sharing an edge can disagree with no principled winner | A layout not expressible by per-row and per-column rulers |
| Configurable vertical alignment in a tall row | Evidence — no described need; row descriptions exist, so this is one field later | Rows tall enough that top alignment reads badly |
| Per-column padding | Simpler-version — one table-wide value satisfies every described case | A column needing to hug its ruler while another needs room |
| Reclaiming width a column was granted but did not use | Evidence — one implementation, unexplained threshold | Measured evidence that tables routinely waste width |
| Caller-controlled weighting of surplus sharing | Evidence — no described need. **Not built in any form**, including as an unexposed parameter ([T1](artifacts/feature-technical-notes.md#t1-column-width-selection)) | A caller needing one column to grow faster than another |
| Border families beyond light plus one strong weight | Evidence, and the character repertoire defines no junction where the two strong families meet ([T2](artifacts/feature-technical-notes.md#t2-junction-appearance-is-derived-not-authored)) | A described need the repertoire actually supports |
| Choosing the strong family per table | Evidence — no described need. One family is fixed for this version | A caller wanting double-line borders |
| Stretching a narrow table to fill the width | Evidence — no described need | A caller wanting full-width tables |

## Open items

1. ~~One junction character in the existing repertoire is wrong.~~ **Discharged** in commit `18cb1eb`, which bound the affected code to the correct character. The check this item called for still stands and is now a plan commitment: junctions cannot be verified against the implementation's own lookup, because a stored sample and the implementation share one source ([T2](artifacts/feature-technical-notes.md#t2-junction-appearance-is-derived-not-authored)).
2. **Selecting a character from a set of line weights is not currently reachable.** It was deferred during a refactor rather than rejected, so restoring it is expected ([D6](artifacts/decision-log.md#d6-border-appearance-is-described-by-line-weights-not-by-glyphs)).
3. **Which color names the theme defines** for headings, cells, rulers, and borders is unsettled and interacts with in-flight theme work. Two documented flows — stacked heading rows and heading columns — cannot be written by a caller until the heading color is nameable.
4. **What counts as a number** for inferred alignment is undefined: signs, thousands separators, exponents, infinities, trailing units, and non-ASCII digits are all unanswered. A decimal-aligned column also needs more width than its longest line, since the integer and fractional parts are measured separately ([D21](artifacts/decision-log.md#d21-inference-ignores-heading-colored-and-empty-cells)).
5. **The weight vocabularies collide.** The existing standalone horizontal rule uses weights numbered zero through two; table rulers use absent, light, and strong. A caller meeting both needs to know they are different scales ([D25](artifacts/decision-log.md#d25-table-rulers-are-separate-vocabulary-from-the-existing-horizontal-rule)).
6. **Padding has no stated upper bound**, and because it is multiplied by column count it is the fastest way to reach the degradation ladder.

## Summary

- **Outcome:** a table described once that lays itself out to whatever width it is rendered into, keeping every line the same width.
- **Actors:** calling programs, plus the theme for appearance.
- **Decisions:** 36 — 22 from the maintainer's direction, 14 from existing conventions and review evidence.
- **Deferred under YAGNI:** 9, each with a reopening trigger.
- **Technical notes:** 4.
- **Open items:** 5 open, 1 discharged.
- **Review:** two passes. Spec stage: 3 specialists, 47 findings. Implementation planning: 3 specialists, 28 consolidated claims, 5 recorded as findings.
