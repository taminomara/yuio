# Research: What layout algorithm should yuio use to draw ASCII tables?

A table renderer gets a grid of cells whose contents are wrapped left-to-right monospace text, plus a total available terminal width. How should it decide each column's width and each row's height? And is a simplified HTML/CSS table layout the right basis for that decision?

**Evidence mode: strict.** Every claim that bears on the recommendation carries a checkable source and is either corroborated independently or marked `[single-source]`.

## Summary

Your instinct is right: HTML's table layout is the right basis, with one correction. Its structure is the near-universal answer. Measure the narrowest and the widest each cell can be, then hand out the available width between those two bounds. Ten terminal table libraries in five languages, three web specifications, and three TeX packages all arrive at that same measurement step, which makes it about as settled as a design question gets.

HTML is a poor guide for exactly the parts you would most want it for. The specification openly declines to define how a cell that spans several columns contributes its width back to them, and it leaves row heights for spanning cells undefined. It also says outright that it is not trying to be optimal. Browser vendors call the specification incomplete. So the sensible move is to take HTML's skeleton and fill its gaps from the terminal libraries that solved the same problem in the same medium. They agree with each other more than the specification agrees with itself.

The squeeze rule is the one real judgment call. When content does not fit, HTML shrinks every column in proportion to how much slack it has, while the terminal libraries repeatedly shave the widest column until the table fits. I recommend the terminal libraries' rule, and the honest reason is a measured trade-off rather than a head count. Shaving the widest column produces tables about one row taller on average, and in roughly a fifth of cases it collapses to giving every stretchy column the same width. What it buys is columns that never wrap at all, which HTML's rule almost never delivers. On the tables people print in practice, where usually only one column is stretchy, the two rules give identical results, so this decision matters less than it first appears.

Three findings about yuio itself matter, and one of them blocks the work.

First, **the word-wrapping function returns lines wider than the width you asked for** whenever text contains a run of two or more spaces. "Done.  Next step here" wrapped at 20 comes back as a single 21-wide line. A table renderer trusts that function to keep cells inside their columns, so this must be fixed first, or the right-hand border will break on ordinary prose.

Second, the box-drawing characters for the borders are already in the codebase, but not as a gift waiting to be unwrapped. They are the leftovers of an accessor API that was added last November and deliberately deleted a month later, and one of the 162 glyphs is wrong.

Third, the document renderer prints line by line and has no way to measure a block before drawing it, which is the real structural work this feature needs.

One limit is deliberate. Research proves that laying out a table to be as short as possible is NP-hard, which is to say that no simple, fast rule can promise the best answer. The same research shows that HTML's algorithm can produce noticeably taller tables than necessary. That matters only if compact output becomes a goal, and if it does, a known fast improvement bolts onto the recommended design rather than replacing it.

- **Confidence:** High on the measurement model and the overall structure. Medium on the squeeze rule, which now rests on a measured comparison rather than a count of implementations.

## Research Results

### The measurement model is settled, and it is HTML's

Every implementation surveyed measures a column's **maximum** width the same way: the widest single *line* of any cell in that column, after splitting on newlines (A24, A37, A38, A39, A40, A41, A44, A46, A48, A51). Ten independent codebases in five languages, no dissent. CSS calls this quantity max-content inline size, "the narrowest inline size it could take while fitting around its contents if none of the soft wrap opportunities within the box were taken" (A6). HTML 4.01 described it in 1999 as "the widest line" (A5).

The **minimum** is where implementations diverge, and it matters more. Three positions exist. The first floors a column at its widest single word. rich does this (A26). pandoc does the same under the name `minCharsNeeded`, and will let a table exceed its target width rather than break a word (A48). tabled derives per-column minimums from content (A53). The second floors at the header width, minimum 1, which is what libsmartcols and `column(1)` do (A49, A51). The third hard-codes a floor: 1 in prettytable, 3 in pandoc's pipe writer (A38, A48). CSS names the first of these: min-content inline size is "the inline size that would fit around its contents if *all* soft wrap opportunities within the box were taken" (A6), which for a monospace cell is the longest unbreakable token (A5).

The choice decides whether you can tell in advance that a table will not fit. A longest-word floor makes the sum of column minimums a real quantity you can test against the budget before allocating anything, so you know up front whether the table can fit at all. A floor of 1 means allocation always "succeeds" and can silently emit a one-character column. comfy-table shipped a fix in 7.0.1 precisely because empty columns measured 0 instead of 1, "causing tables to exceed specified dimensions" (A35).

### HTML's algorithm is real, small, and deliberately incomplete

The core is three cases (A5, corroborated by A1 and A4). If the sum of column minimums exceeds the available width, assign the minimums and overflow. If the sum of maximums fits, assign the maximums. Otherwise, let `W` be the surplus above the minimum table width and `D` the total elasticity. Each column then gets `min_c + d_c × W / D`, where `d_c = max_c − min_c`. CSS 2.1 and 2.2 restate the same shape and note it "generally requires no more than two passes" (A1, A2).

Both CSS versions then disclaim it: "UAs are not required to implement this algorithm… they can use any other algorithm even if it results in different behavior", and "CSS does not define an 'optimal' layout for tables since, in many cases, what is optimal is a matter of taste" (A1, A2). Chromium's own engineering write-up describes the historical situation as "the tables specification being incomplete and lacking detail" (A10). CSS Tables Level 3 is the draft that tries to fix this. It says of itself "This spec is not yet ready for implementation", and describes the inherited models it documents as "insane (in the sense they are buggy, not interoperable and not CSSish at all)" (A3).

The elasticity rule is better than it first appears for terminal data. A column whose content is a single short token has `min = max`, so `d = 0` and it receives exactly its content width. A "Qty" column is not squeezed at all. Only genuinely wrappable columns contend. That property is what makes O1 competitive with the terminal libraries' rule rather than obviously worse.

### The gaps in the specification are exactly the parts you would want it for

For column spans, CSS 2.1 says only "increase the minimum widths of the columns it spans so that together, they are at least as wide as the cell", with no rule for apportioning the increase (A1). HTML 4.01 offers two candidate rules and endorses neither: apportion evenly, or weight by the unspanned cells (A5). The most concrete published text is an *obsolete*, unmaintained CSSWG draft (A4). Its rule: aggregate single-span cells first, then distribute spanning cells' minimum width, then their preferred width, proportionally across the spanned columns. It applies a strict priority of percentage > fixed > auto columns, and a final rounding fixup.

For row spans, CSS 2.1 states outright that it "does not specify how cells that span more than one row affect row height calculations except that the sum of the row heights involved must be great enough to encompass the cell" (A1).

The TeX family shows what naive span handling costs. `longtable` inherits TeX's `\halign` behaviour, which attributes a spanning entry's entire width to its *last* column. Early passes therefore make the leading columns too narrow, and the correction ripples across LaTeX runs, which "typically… converge[s] after three or four passes" (A9). `tabulary` documents that "if the multicolumn text turns out to be longer than the final calculated widths of the columns that it spans, then the final table will be too wide" (A8). `tabularx` tells you not to span flexible columns at all (A7).

Most terminal libraries dodge the problem entirely. rich has had an open colspan request since 2020 (A31), and a maintainer-community answer from February 2025 confirms "I don't think Rich tables support colspan/rowspan" (A32). comfy-table lists spanning cells under features that "will most likely not be added" (A36).

The one readable terminal-side algorithm is cli-table3's, and it is good (A44). Non-spanning cells set the per-column baseline. Then for each spanning cell, sum its spanned columns plus separators; if the spanner wants more, distribute the shortfall evenly across only the spanned columns that are not fixed-width. Its elegance is structural: the rule is implemented once in a function parameterised over `(colSpan, desiredWidth)` and `(rowSpan, desiredHeight)`, so **row spans are handled by the identical code path** (A44). Within terminal renderers this is `[single-source]`: tablewriter and tabled support spans but do not document their fold-back rule (A43, A54).

### When content does not fit: five strategies, two that matter

This is where implementations genuinely diverge, and the differences are visible in output.

**Don't fit at all.** tabulate sizes columns independently and emits whatever results, regardless of terminal width (A37). Same for gajus/`table` (A46, A47). terminaltables goes halfway, exposing a `column_max_width(i)` budget helper but implementing no shrinking (A40). This is deliberate separation, not oversight: per-column caps give the caller the lever.

**One-shot proportional scale.** prettytable computes `scale = (max_table_width − markup) / (current − markup)` and multiplies every column by it, clamping at 1, in a single non-iterative pass (A38). Pandoc's pipe writer does the equivalent with author-declared relative widths (A48). This penalises columns in proportion to what they already have: a 4-wide column and a 60-wide column both lose the same *fraction*, damaging the narrow one relative to its content.

**Equal division.** tablewriter derives a per-column cap by dividing total width by column count when `MaxWidth` is set (A43); texttable reaches the same place iteratively with a round-robin loop handing out one character per column per pass (A39). As the sole rule this is bad: it wraps a "Yes/No" column to the same width as a paragraph. As a *final* step applied to already-filtered columns it is entirely reasonable, which is exactly how comfy-table uses it (A33).

**Max-min fair share (water-filling).** comfy-table's documented seven steps are precisely this. Compute the average share of remaining space; fix every column needing *less* than the average and return its surplus to the pot; recompute; repeat until no column fits below average; then split the remainder evenly (A33). rich's `ratio_resolve` independently uses the same fixed-point shape from the other direction (A25).

**Greedy shrink-the-widest.** rich's `_collapse_widths` finds the widest and second-widest *wrappable* column and reduces the widest toward the second-widest while excess remains (A24). tabled runs `while width != total_width`, asks a pluggable `Peaker` which column to cut, and decrements by exactly 1 (A53). With `PriorityMax`, which "goes over the biggest column first", this is identical in effect (A52). lipgloss's third shrink pass does the same (A41). Three independent implementations in two languages.

**These last two are the same algorithm under two names.** Water-filling raises every column's allocation from below until it meets that column's demand, freezing the satisfied ones as it goes. Levelling cuts the widest column from above until the table fits. Both land on `alloc_c = clamp(λ, min_c, max_c)` for whatever level `λ` makes the total equal the budget: they approach the same water level from opposite directions. Tested over 12,146 random instances in the squeeze case, they produce **zero** genuinely different allocations. 9,545 are identical outright, and the remaining 2,601 differ only in which column absorbs the integer remainder, with identical multisets in every case (V3). The apparent counterexample, maximums `[13, 21, 59]` with minimums `[6, 1, 29]` at budget 44, resolves to `[7, 8, 29]` under levelling and `[8, 7, 29]` under water-filling: the same allocation with a different tie-break.

**Both are in turn one setting of the flexbox algorithm.** CSS Flexbox §9.7, "Resolving Flexible Lengths", is a freeze-and-retry loop. Freeze the inflexible items; then repeatedly compute the remaining free space, distribute it among unfrozen items in proportion to a per-item factor, clamp each against its min and max main size, freeze the violators, and loop until none violate (A76, A14). Water-filling is that loop with every factor equal. HTML tables' `min_c + d_c × W / D` is that loop with the factor set to each column's elasticity. rich's `ratio` columns are that loop with an author-supplied factor (A24, A25). **So the design decision is not which of these algorithms to implement. It is one loop, and the decision is what weight to put in it.**

Flexbox's shrink rule lands closer to HTML tables than to water-filling, which is worth noting separately. Negative free space is distributed in proportion to `flex-shrink × flex-basis`, the "scaled flex shrink factor", so items shrink in proportion to how much they *can* give (A76, A14). That is the same idea as `d × W / D`.

### A sixth strategy asks why a column is wide, not how wide

libsmartcols is the outlier and the most sophisticated thing in either survey. It computes a per-column mean and standard deviation, and sorts columns by `avg + 3σ`. A seven-stage reduction machine then attacks columns explicitly marked truncatable or "no-extremes" first, then high-deviation columns, then everything, clamping to `avg + nσ` (A51). `column(1)` exposes this as `--table-noextreme`, documented as "longer-than-average content should be ignored when calculating the column width" and **on by default for the last visible column** (A49). lipgloss independently reached a weaker version using the median (A41).

The insight both encode: a column is often not wide because it needs to be, but because one row has a monster value in it. For file listings, process tables and log tables this produces visibly better output than any pure-geometry rule. It also triples the implementation's complexity: libsmartcols needs a hand-rolled integer square root, and a stage machine whose stages exist precisely because earlier stages sometimes make no progress (A51). And it makes output data-dependent, which is hostile to golden-file testing.

### Row height is unanimous, and feedback into width is nearly absent

Every library that wraps decides row height identically: fix widths first, wrap every cell to its column width, set the row height to the maximum resulting line count (A24, A37, A38, A39, A41, A44). Seven independent implementations, no dissent. Vertical alignment of short cells within a tall row is a separate per-cell setting (A37, A39).

Height feeding *back* into width has exactly one instance in the survey: comfy-table's step 6, `optimize_space_after_split()` (A33). It simulates splitting a column's content at delimiters and, if the longest resulting line saves at least 3 characters, fixes the column to the smaller width and frees the slack. This reclaims the space wasted when a column is allocated 40 columns but, once wrapped, never exceeds 31. It is `[single-source]`.

Every specified system handles the circularity the same way: measure widths, then ask for height at that width. GTK is most explicit: two initial passes, first measuring minimum and natural width with no height context, then measuring height "contextual to that width" (A12). Qt exposes the same as an opt-in `heightForWidth()` flag (A11). CSS's "no more than two passes" amounts to the same thing (A2).

### The literature says no simple rule can be optimal, and names what HTML costs you

Choosing column widths to minimise total table height at a fixed maximum width is NP-hard (A19, cited independently by A16 and A17). The reason is that a text cell can take only a discrete set of (width, height) configurations, one per number of wrapped lines. The formalisation is clean: minimise total height subject to each cell taking a configuration from its set, spanned columns being wide enough, spanned rows tall enough, and total width within budget (A16). Usefully, the per-cell candidate set is small: a cell with `W` line-break opportunities has at most `W` minimal configurations for uniform-height text (A16), which for monospace terminal text is exactly the case.

The literature is directly critical of HTML's output quality. The corpus used in this line of work was assembled from tables "that were hard to solve in the sense that the standard HTML table layout algorithm did not find the minimal height layout" (A16); the same paper prints Mozilla's layout beside the minimal-height layout of the same table. A17 states Gecko's "automatic table layouts can be far from the most compact." A greedy alternative repeatedly adjusts the single column with the best height-per-width trade. It is reported as polynomial-time, "fast enough to be used in online applications", and giving "significantly more compact layout than is obtained with HTML's recommended table layout algorithm" (A18).

**Conflict, unresolved.** A17 describes that greedy heuristic as starting from the *narrowest* layout and iteratively widening; A18's abstract describes starting from the *widest* and iteratively narrowing. Both directions appear in this line of work and I could not fetch either full text to settle it (A17, A18).

Exact optimisation is practical on real data: almost all of a 2000-table corpus of hard real-world tables solved in under a second (A16, A17). But it is worst-case non-polynomial unless P=NP (A17, A19), and A16 positions these methods as a benchmark against which to judge heuristics rather than as the production answer. A Cassowary-style constraint solver (A21) is a different shape of answer: it is a *linear* solver, and the hard part here is the *discrete* choice of line-break configuration, so the published continuous formulations are explicitly approximations (A17).

**Negative result, twice over.** No published specification exists for monospace terminal table layout; the search surfaced only library implementations and character-width work (A23). And no terminal renderer in the survey optimises column widths to minimise total table height: every hit for that idea came from the browser, GUI and operations-research worlds (A55).

### What yuio already has, and the wrapping bug that blocks it

**The border-drawing characters exist, but as the residue of a deleted API rather than an unfinished one.** `yuio/theme.py:1852-1940` defines a `TableJunction` IntFlag, which assigns two bits per compass direction (`0` absent, `1` light, `3` heavy) plus an `ALT_STYLE` bit, and two lookup tables, `_TABLE_SYMBOLS_UNICODE` and `_TABLE_SYMBOLS_ASCII` (A72). Each holds **162** entries over an identical key set, which is `3⁴ × 2`: complete coverage of the encoding space. `ALT_STYLE` does not select a double-line family. It reinterprets the per-direction code `3` as *double* instead of *heavy*, while code `1` still renders light, so `0x1D0` is `╙`, double upward but single rightward.

**One shipped glyph is wrong**: `theme.py:1893` binds `0x03C` to `┎`, but `0x03C` decodes as east-heavy plus south-heavy and must be `┏`; `┎` is already correctly bound at `0x01C` (V5).

Nothing constructs a `TableJunction`, nothing indexes either table, and there is no `Theme.get_table_symbol()` accessor to match the existing `get_msg_decoration` (A73). That accessor is not missing so much as removed. Commit `41a7092` (2025-11-25) introduced the tables *together with* a full `Theme.table_drawing_symbols` system, including per-class override tracking and `set_table_drawing_symbol`. Commit `0e08917` ("Full data in repr context", 2025-12-22) deleted all of it a month later, while leaving the tables behind (V5).

**The wrapping function has a real bug that this feature would land on immediately.** `ColorizedString.wrap(w)` can return lines wider than `w`. `ColorizedString("Done.  Next step here").wrap(20)` returns a single line of width 21; the minimal case is `ColorizedString("a  a a").wrap(5)` returning width 6 (V1, verified directly). The cause is at `yuio/string.py:1951-1955`: `_append_space` emits *n* spaces but credits only 1 to the running line width, so every non-collapsed multi-space run under-counts by `n − 1`. A table renderer allocates a column width, wraps to it, and then draws a border immediately after. So this reaches users as a broken right-hand border on any cell containing a double space, which includes ordinary prose and existing `--help` text.

**Everything else the algorithm needs is present and fits.** `yuio.string.line_width` is one pure-stdlib function measuring East Asian Wide/Fullwidth as 2 cells and skipping combining and control categories (A56). The decision *not* to bundle `wcwidth` is already made and recorded in a source comment, with the grapheme-cluster limitation documented in the docstring.

Aside from the defect above, `ColorizedString.wrap()` is a full-featured custom wrapper. It is width-aware for wide characters, preserves colors and links across breaks, and offers hanging indents, no-wrap regions, an overflow ellipsis, and a documented policy for over-long words (A59). Once it is fixed, `len(cs.wrap(w))` is the "height of this cell at width `w`" oracle every candidate algorithm needs, and it is cheap. `yuio.string.Wrap` already demonstrates reducing an inner width and re-rendering content into it (A60).

Wide-char-aware padding and truncation also already exist and are reachable publicly. `_apply_format` is private, but `ColorizedString.percent_format` exposes it, and it is genuinely cell-correct: `'[%-6s]' % '日本'` gives `'[日本  ]'` at width 8, and `'[%.4s]' % '日本語x'` truncates to `'[日本]'` at width 6 (A58, V7). What is missing is an ergonomic `truncate(w)` / `pad(w)` method, not the machinery behind one.

**The structural gap is the document renderer.** `yuio.doc.Formatter` is purely streaming: it maintains an indent stack, calls `.wrap(self.width, …)` on each leaf, and appends to an output list written at exactly one site and never revisited (A61). It has no notion of rendering into a box of width `W` and reporting a height. Its abstract syntax tree (AST) has no table, row or cell node, and both the Markdown and RST parsers explicitly do not support tables: they silently swallow table syntax into a `Paragraph`, which the formatter then reflows and destroys (A62).

**A height-for-width protocol does exist, but only in the widget system, and it implements the very rule this report declines to use.** `Widget.layout(rc) -> (min_h, max_h)` reads width from the current frame and returns a height range, and `draw` is contractually guaranteed a frame height inside that range. `Text.layout` is the reference implementation, caching the wrap result keyed on width (A64). `VerticalLayout` distributes a constrained dimension across children given per-item min/max, accumulating in float to avoid rounding drift (A65). Its rule is `min_h + scale × (max_h − min_h)` where `scale = (available − Σmin) / (Σmax − Σmin)`, which is *literally* HTML's `min + d × W / D` applied to the vertical axis (V2). So yuio's only existing min/max distribution precedent implements the elasticity-proportional rule, while the recommendation below adopts a different one for columns. That inconsistency is deliberate, but it should be a conscious choice.

The widget system also has a real character-grid canvas with clipping frames (A69), whereas ordinary `yuio.io` output never touches it and is a stream of already-escaped strings (A70). A table renderer usable from both must therefore produce `list[ColorizedString]`, as `doc.Formatter` does.

**Existing column-ish layout is all hard-coded.** CLI `--help` achieves its two-column effect entirely with hanging indents and a constant `_ARGS_COLUMN_WIDTH = 26` (narrow variant 8), with per-row overflow when the lead is too long. There is no measurement pass and no negotiation (A63). The `Grid` widget gives every column the same width, computed once as the max natural item width, and its cells are single-line only (A66). `Hr` tiles start/middle/end decorations to an exact cell width and drops caps that do not fit (A67). `parse._CodeRenderer` sets a precedent for refusing to render below a minimum width rather than emitting garbage (A68).

**Testing conventions are established and directly reusable.** Renderer output is pinned with `pytest-regressions` golden files under `test/regression_data/<module>/`, serialised as AST dump plus separator plus rendered text. Anything drawn through `RenderContext` is asserted against a `RcCompare` screen grid, which itself enforces equal `line_width` across rows, making it wide-char aware (A74).

**No prior design decisions are being re-derived.** A sweep of the changelog, planning documents, examples, docs, branches, stashes and git log found no table, grid or column-layout work beyond the unused `TableJunction` and the option `Grid` widget (A75).

## Options to Consider

### O0: Do not fit at all, using natural widths plus caller-supplied per-column caps

- **What it is:** Size every column to its content, emit the table at whatever width results, and give the caller per-column maximum widths as the only lever. No total-width budget, no distribution rule, no iteration.
- **Trade-offs:** This is what the largest single bloc of surveyed implementations chose: tabulate, gajus/`table` and terminaltables, three of ten. They chose it deliberately, with terminaltables going as far as exposing a budget helper while refusing to shrink. It is trivially correct, has no termination question, never emits a one-character column, and pushes policy to whoever knows what the data means. It also demands the least new machinery in exactly the subsystem this report identifies as the blocker: a natural-width table needs no measure pass, so it composes with the streaming `doc.Formatter` as it stands. Against it: a wide table exceeds the terminal and wraps at the terminal's mercy, destroying the box drawing. And yuio always knows a target width, since one is resolved for every render path including non-TTY output.
- **Rests on:** (A37), (A40), (A46), (A47); the yuio constraint (A61), (A70), (A71)
- **Evidence status:** corroborated across three independent libraries
- **Disposition:** rejected on the record, not by omission. A library that resolves a width for every render and draws borders around content cannot abdicate the fitting decision to the caller.

### O1: Simplified CSS/HTML auto table layout, the candidate as framed

- **What it is:** Per cell, compute min-content (widest unbreakable token) and max-content (longest unbroken line) width. Per column, take the max over non-spanning cells. Then apply the three-case distribution, apportioning the deficit as `min_c + d_c × W / D`, in proportion to each column's own elasticity.
- **Trade-offs:** The most-documented and most-implemented table algorithm in existence, with three mutually corroborating published statements and trivially cheap inputs for monospace text (two integers per cell). It degrades predictably when nothing fits. Against it: its authors decline to call it optimal, colspan apportionment is left to the implementer with two competing candidates, and rowspan height distribution is undefined. The research literature also demonstrates concrete tables where it produces markedly taller output than necessary. And it brings percentage widths and border-collapse machinery a terminal renderer does not need.
- **Rests on:** (A1), (A2), (A4), (A5), (A6); criticism (A16), (A17), (A18)
- **Evidence status:** corroborated; the algorithm across A1/A4/A5, the criticism across A16/A17/A18

### O2: CSS fixed layout, taking explicit widths, else the first row, else an equal split

- **What it is:** Column widths come from explicit widths, then from the first row's cells, then equal division of the remainder; content below row 1 is ignored for sizing.
- **Trade-offs:** Single-pass, content-independent, trivially predictable, and streaming-friendly: you can emit row 1 and every subsequent row without buffering the table. It is also the only table algorithm CSS makes mandatory to follow when selected. But a long cell in row 50 wraps badly, and CSS 2.1 itself leaves the "later row has more columns" case undefined.
- **Rests on:** (A1), (A3)
- **Evidence status:** corroborated

### O3 and O4: Uniform-weight freeze-and-retry — max-min fair share, reached from below or above

> **These were listed as two options and are one.** O3 approached the water level from below by satisfying the cheapest columns first; O4 approached it from above by cutting the widest. Both compute `alloc_c = clamp(λ, min_c, max_c)`, and testing found zero genuinely different allocations between them (V3). They are kept under one heading rather than renumbered so existing citations still resolve.

- **What it is:** Run the freeze-and-retry loop with a uniform weight. Either raise every column from its minimum until it meets its demand, freezing satisfied columns and returning their surplus, or start at the maximums and cut the widest shrinkable column until the budget is met. Both converge on the same level.
- **Trade-offs:** Cheap columns are fully satisfied, only genuinely greedy columns contend, and it degrades gracefully: no contention means "leave natural", total contention means equal division. It terminates in at most one pass per column. The cut-from-above form is the most-implemented shrink rule in the survey, present in three independent projects across two languages, and it is trivially explainable and easy to make configurable — tabled's `Peaker` turns "which column to cut" into a one-method trait, which also makes O6 a plug-in rather than a rival. Measured against O1 over 593 synthetic tables, it costs about one row of height on average, with O1 strictly shorter 48% of the time against 4%. In 19% of multi-elastic-column cases it collapses to giving every stretchy column an identical width. What it buys is columns that never wrap: a mean of 0.71 fully-unwrapped columns against O1's 0.02, a metric O1 never wins (V2). Two risks, both about implementation rather than the rule. Lower bounds must be enforced *inside* the loop by freezing on violation, not once before it — doing it up front is what makes comfy-table diverge from the ideal, and its changelog records three width defects of exactly that kind (A33, A35, V3). And the termination condition must be explicit: rich's `break` on `not column_difference` exits with the table still over budget once the wrappable columns have levelled flat (A24).
- **Rests on:** (A24), (A25), (A33), (A34), (A35), (A41), (A52), (A53); the general form (A76)
- **Evidence status:** corroborated by five independent implementations, and identified as the uniform-weight case of a specified algorithm (A76)

### O5: One-shot proportional scale-down

- **What it is:** Compute a single scale factor from the over-budget amount and multiply every column width by it, clamping at a floor.
- **Trade-offs:** One line of code, no loop, no termination question, exactly predictable, and it preserves the relative visual weight the content asked for. But it damages narrow columns in proportion to their size, and its floor of 1 means it can and will emit a one-character column. Integer rounding also means the sum does not land on the target without a fixup patched onto the last column.
- **Rests on:** (A38), (A48)
- **Evidence status:** corroborated by two independent implementations in different languages

### O6: Outlier-statistics staged reduction

- **What it is:** Compute per-column mean and standard deviation of cell widths, sort by `avg + 3σ`, and reduce outlier columns toward `avg + nσ` in staged passes, prioritising columns explicitly marked truncatable or "ignore extremes".
- **Trade-offs:** The only strategy that asks *why* a column is wide. A column that is 80 wide because of one pathological row gets cut back to its typical width, while a uniformly-80-wide column is left alone. A maintainer thought this good enough to enable by default for the last column. It is by far the most complex option, needs the per-column flags to have anything to prioritise, and makes output data-dependent, which is hostile to yuio's golden-file testing convention. **This is not a rival to O4; it is a priority function inside it** (V8). O4's loop asks "which column do I cut next?"; O6 answers "the one with the largest gap over `avg + 3σ`" instead of "the widest". Framing it as an alternative base algorithm overstates both its cost and its commitment: as a pluggable priority shipped off by default, the golden-file objection largely dissolves.
- **Rests on:** (A41), (A49), (A50), (A51); composability (A52); testing friction (A74)
- **Evidence status:** corroborated; libsmartcols and lipgloss reached the outlier idea independently

### O7: Height-minimising greedy refinement (an add-on, not a base)

- **What it is:** After an initial allocation, repeatedly adjust the single column with the best height-per-width trade. Or run comfy-table's cheaper variant, which reclaims slack when a column's wrapped content never reaches its allocated width.
- **Trade-offs:** Directly optimises the objective that matters for wrapped text, total rendered height, rather than a width proxy. It is reported as polynomial-time and significantly more compact than HTML's rule. It composes: it runs *on top of* any base allocation and needs only a "height of this cell at width w" function, which yuio already has for free. But the two published descriptions disagree on the direction of the greedy walk, neither full text was fetchable, and the cheap variant is single-source with an unjustified magic threshold.
- **Rests on:** (A16), (A17), (A18); cheap variant (A33); oracle available (A59)
- **Evidence status:** corroborated on existence, benefit and polynomial-time character; the algorithm's details are `[single-source]` and internally conflicting

### O8: Exact optimisation or constraint solving

- **What it is:** Model the problem as choosing a line-break configuration per cell and solve to optimality with A*, constraint programming, or a MIP. Or express widths and spans as linear constraints and solve with a Cassowary-style solver.
- **Trade-offs:** The only family that provably minimises table height, handles spanning cells natively, and empirically solved almost all of a corpus of hard real-world tables in under a second. But it is worst-case non-polynomial unless P=NP, and its own authors position it as a benchmark rather than a production renderer. A constraint solver also solves a *different* problem: expressive policy, not the discrete configuration choice that makes this hard. Either way it means a solver in a library whose entire runtime dependency footprint is `typing-extensions`.
- **Rests on:** (A16), (A17), (A19), (A21)
- **Evidence status:** corroborated

## Recommendation

- **Recommendation:** Build **O1's skeleton with O4's squeeze rule**, take cli-table3's span rule for spans, and hold **O7's cheap slack-reclamation pass** back for later (see step 7). Concretely:

  0. **Fix the wrapper first.** `ColorizedString.wrap(w)` currently returns lines wider than `w` for any text containing a run of two or more spaces, because `yuio/string.py:1951-1955` emits *n* spaces while crediting 1 to the line width. The whole algorithm rests on `wrap` being truthful about width; until it is, the table's right border breaks on ordinary prose. Add a post-wrap width assertion in the layout pass regardless, since the wrapper's documented long-word policy also permits over-width output when `break_long_words=False` (V1).
  1. **Measure per column**: `max` = widest line over its cells, `min` = longest unbreakable token, floored by the header's own width. Compute both on `ColorizedString` via the existing `line_width` (A56, A58).
  2. **Mark each column shrinkable or not.** Explicit-width and no-wrap columns are excluded from reduction. Two independent implementations agree this belongs as a per-column property (A24, A51).
  3. **Take HTML's three cases** (A5), keyed on *effective* minimums: a non-shrinkable column contributes its fixed width, not its min-content width. If effective minimums do not fit → case 1; if maximums fit → assign maximums; otherwise squeeze. Using content minimums here instead breaks the case split. Take a fixed 20-wide column with min-content 5, alongside a shrinkable `(2, 10)` column, at budget 21: the sum of content minimums classifies this as squeezable, but step 4 can free only 8 of the 9 cells needed, so the algorithm overshoots in the case it had promised would fit (V4).
  4. **Squeeze with a uniform-weight freeze-and-retry loop.** Distribute the budget among unfrozen shrinkable columns, clamp each against its minimum and maximum, freeze the violators, and repeat until none violate. Implemented from above, this is "cut the widest shrinkable column toward the second-widest" (A24, A41, A53); implemented from below, it is water-filling (A33). The two produce the same allocation (V3). Three things must be right. Enforce lower bounds *inside* the loop by freezing on violation, never once before it (A33, A35, V3). Terminate explicitly on *both* budget-met and all-columns-at-minimum, and decide deliberately what residual overflow does — do not adopt rich's early `break`, an evidenced path to silent over-width output (A24, A35). And make the weight a parameter rather than hard-coding uniformity: **HTML's elasticity rule, rich's author-supplied ratios, and this recommendation are one loop with three different weights** (A76), so parameterising costs nothing now and buys every alternative later. Make the cut-priority pluggable on the same principle, so O6's outlier statistics drop in without restructuring (A52, V8).
  5. **Spans**, if supported: non-spanning cells set the baseline; then distribute each spanner's shortfall evenly over its non-fixed spanned columns. Implement it once, generically, so row spans reuse the code (A44). **This step rests on one unreplicated implementation**, as the evidence basis below explains. Treat it as the first thing to cut if scope tightens.
  6. **Row height** = maximum wrapped line count across the row, computed after widths are final, with per-cell vertical alignment (A24, A37, A38, A39, A41, A44).
  7. **Do not build slack reclamation yet.** Reclaiming a column's unused width after wrapping is a genuinely good idea (A33). But it is single-sourced with an unexplained 3-character threshold, and shipping it behind an off-by-default flag is dead code that will not survive the first refactor and will teach you nothing (V8). Instead take the part that costs nothing: **factor the height oracle out as its own function**, so both this and O7's height-minimising refinement can be added later against a stable seam.

  **Case 1 needs a decision, not a default.** "Assign minimums and overflow" is HTML's answer (A5), but it is the opposite of what yuio does everywhere else: `parse._CodeRenderer` returns an empty string rather than render below width 10 (A68), and the CLI help formatter switches to a narrow 8-cell layout below width 50 rather than overflow (A63). Overflow also collides with the widget test harness, which raises rather than diffs when a rendered row exceeds its frame (A74, V6). Record a minimum viable table width and an explicit policy: clip, refuse, or overflow. Note that the widget path and the `doc.Formatter` path may warrant different answers, since only the widget path is width-policed.

- **Evidence basis:**

  **Corroborated, load-bearing.** The max-content measurement rule is the strongest convergence in the entire body of evidence: ten independent implementations (A24, A37, A38, A39, A40, A41, A44, A46, A48, A51) plus three specifications (A1, A5, A6). The longest-word minimum is corroborated by rich and pandoc independently (A26, A48), with the header floor corroborated by libsmartcols and `column(1)` (A49, A51). The three-case structure is stated in three independent primary documents (A1, A4, A5). The squeeze-the-widest rule is corroborated by three independent terminal implementations (A24, A41, A53). The row-height rule is corroborated by seven implementations with no dissent (A24, A37, A38, A39, A41, A44). Explicit two-condition termination is corroborated by tabled and libsmartcols (A51, A53). Width-then-height-at-that-width ordering is corroborated by GTK, Qt and CSS (A2, A11, A12).

  **Measured rather than cited.** The choice of levelling over HTML's elasticity-proportional rule rests on a direct comparison run during validation, not on a published source. Over 593 synthetic tables, levelling costs about one row of height, with O1 strictly shorter in 48% of cases against O4's 4%. Levelling also degenerates to equal width across all elastic columns in 19% of multi-elastic cases. In exchange it delivers a mean 0.71 never-wrapped columns against O1's 0.02, a metric O1 never wins (V2). On realistic terminal data, where most columns have `min == max` and only one column is elastic, the two rules are provably identical, so the decision is a no-op for the majority of tables.

  **Single-source, and load-bearing where it appears.** The span fold-back rule is cli-table3 only within terminal renderers (A44); its shape matches the obsolete CSSWG draft's independent formulation (A4), which is the closest thing to corroboration available. Discounting A44 leaves step 5 with no terminal-side evidence at all. It is the only artifact in the recommendation whose removal breaks a step (V9). Calling it "not load-bearing" would be a dodge: a step you are recommending is load-bearing by construction. rich's flex-weight column ratios are rich only (A24, A25, A28). Slack reclamation is comfy-table only (A33), which is why step 7 defers it rather than shipping it dark.

  **Codebase anchors (current-state, no corroboration gate).** The measurement primitives fit, and the wrap oracle will fit once it is fixed (A56, A58, A59, V1). The border-drawing tables exist, but they are the residue of a deleted accessor API and contain one wrong glyph (A72, V5). The document renderer is streaming, with no measure pass and no table AST node (A61, A62). A height-for-width protocol and a min/max distribution precedent exist, but only in the widget system and only vertically, and that precedent implements the *rejected* elasticity-proportional rule (A64, A65, V2). Non-widget output is line-streamed with no canvas, so the renderer must emit `list[ColorizedString]` (A70). The testing conventions to pin the output already exist, and they are stricter than a diff (A74).

  **Explicitly not the basis of this recommendation.** O8's optimality guarantee is out: the complexity result is corroborated (A16, A17, A19), but a solver contradicts yuio's single-runtime-dependency posture. CSS Grid's track sizing is out too (A22): its step text was not retrievable, and an algorithm that cannot be described cannot be recommended. A29 (DeepWiki) is excluded from every corroboration count: it is machine-generated from the same file as A24 and cannot corroborate a reading of it (V9). A35 (comfy-table's changelog) supports only the narrow claim that *that project* shipped three over-width defects, not a general claim about the medium (V9).

  **Where the evidence does not settle it.** If minimising rendered height becomes a goal, this design is demonstrably suboptimal. Note that the papers measured *HTML's* rule (A16, A17, A18), and the validation measurements show levelling is in turn taller than HTML's, so the gap is wider than the citations alone establish (V2). The deciding evidence I could not obtain is the pseudocode of the height-minimising greedy heuristic, whose two published descriptions disagree on the direction of the walk (A17 versus A18). What would settle it: the full text of Marriott, Moulder & Hurst, *HTML automatic table layout*, ACM TWEB 7(1), 2013, and Hurst, Marriott & Moulder, *Toward tighter tables*, DocEng 2005. Until then, step 7's factored-out height oracle is what keeps that door open.

## Validation

An adversarial pass attacked the evidence, the options framing, the recommendation, and the integrity of the evidence-gathering. It verified the codebase citations by reading and executing them, rather than by confirming that the cited lines exist. It also implemented the competing distribution rules to measure them. Findings are ranked most-severe first. Three findings that bear on yuio's own source were re-verified independently before being written into this report.

### V1: `ColorizedString.wrap(w)` returns lines wider than `w`

- **Strategy:** Challenge the Evidence
- **Investigation:** Fuzzed `wrap()` over 4000 random strings at widths 1–11, then reduced to a minimal counterexample; read `yuio/string.py:1951-1955`, `:2179-2186`. Re-verified directly.
- **Result:** **Refuted.** The report's claim that the wrap oracle is "already correct for this purpose" does not hold.
- **Impact:** `ColorizedString("a  a a").wrap(5)` returns one line of width 6, and `ColorizedString("Done.  Next step here").wrap(20)` returns one line of width 21. `_append_space` emits *n* spaces but credits 1 to `current_line_width`, so every non-collapsed multi-space run under-counts by `n − 1`. Meanwhile `_try_fit_word` tests the fit with the true run length, so the two disagree. Crediting the real width takes over-width instances from 68/4000 to 0/4000 for `w ≥ 2`. This became step 0 of the recommendation. It is not recorded in `docs/plans/yuio-source-bugs.md`.

### V2: The squeeze rule was picked on the wrong basis; a measured comparison was available

- **Strategy:** Challenge the Recommendation
- **Investigation:** Implemented both distribution rules plus a renderer using yuio's own `wrap`, and measured rendered height and unwrapped-column count over 593 synthetic tables with at least two elastic columns, plus a hand-built help-style table at width 60. Read `yuio/widget.py:2478-2519`.
- **Result:** **Partially Refuted.** The conclusion survives; the stated justification does not.
- **Impact:** At width 60 with columns `(12,12) (9,26) (11,63)`, HTML's rule gives `[12, 16, 32]` and a 7-row table, while levelling gives `[12, 24, 24]` and a 9-row table. Across the sweep, HTML's rule is strictly shorter 48% of the time against levelling's 4%, costing levelling a mean of 1.01 rows. Levelling also collapses to equal width across elastic columns in 19% of cases. What saves the pick is the counter-metric: levelling leaves a mean 0.71 fully-unwrapped columns against 0.02, and HTML's rule never wins that metric. Separately, `VerticalLayout.draw` at `yuio/widget.py:2478-2489` implements `min + scale × (max − min)`, which is HTML's rejected rule, so yuio's only existing precedent points the other way. The recommendation's justification was rewritten around the measurement, and the Summary now records that on realistic data with one elastic column the two rules coincide.

### V3: The claimed convergence between water-filling and shrink-the-widest is false — *later overturned*

> **Superseded.** This finding was itself refuted after the validation pass, by a question about whether max-min fair share is the flexbox algorithm. It is retained in full below, followed by the correction, because the reasoning error it contains is instructive: an implementation was measured and its behaviour attributed to the algorithm it implements.

- **Strategy:** Challenge the Evidence
- **Investigation:** Implemented comfy-table's water-filling against O4's levelling over 3000 instances restricted to the squeeze case, after rewriting the water-filling implementation twice until it respected the budget.
- **Result:** **Refuted.**
- **Impact as originally recorded:** Identical allocations in 1530/3000 = 51.0% of cases, mean L1 difference 1.17 cells, worst 12. They diverge systematically when minimums bind: at maximums `[13, 21, 59]`, minimums `[6, 1, 29]`, budget 44, water-filling produces a two-cell column while levelling does not.
- **Correction:** The two algorithms are identical; the measurement compared *comfy-table's particular implementation* against ideal levelling. Both idealised rules produce `alloc_c = clamp(λ, min_c, max_c)` for the level `λ` that exhausts the budget, so they cannot disagree. Re-tested over 12,146 instances: 9,545 identical outright, 2,601 differing only in which column takes the integer remainder, and **zero** with differing multisets. The cited counterexample yields `[7, 8, 29]` and `[8, 7, 29]` — the same allocation. Two signals were missed at the time: the validator reported rewriting its water-filling implementation twice "until `sum(alloc) ≤ budget` held", which fixes budget compliance without establishing max-min fairness; and its output `[13, 2, 29]` starves one column to 2 while another keeps its full 13, which is not a max-min fair allocation by definition. comfy-table can genuinely diverge, but for an implementation reason rather than an algorithmic one — its step 2 enforces lower boundaries once, before the loop, rather than freezing on violation inside it (A33), which is exactly the defect class its own changelog records three times (A35). The original convergence claim was correct and has been restored, generalised through the flexbox connection (A76).

### V4: Steps 3 and 4 fought each other over what a column minimum is

- **Strategy:** Challenge the Recommendation
- **Investigation:** Traced the composite's arithmetic by hand against HTML's precondition for its third case.
- **Result:** **Refuted.** This is a real seam defect.
- **Impact:** Take a fixed 20-wide column with min-content 5, excluded from reduction, alongside a shrinkable `(2, 10)` column, at budget 21. The sum of content minimums is 7, so step 3 classifies this as squeezable and promises it will fit, but step 4 can free only 8 of the 9 cells needed. HTML does not have this hole, because in CSS a column with zero elasticity has `min == max`. Step 2 broke that invariant by decoupling "excluded from reduction" from "min equals max". Step 3 now tests effective minimums.

### V5: The box-drawing artifact was wrong in three ways, including a live glyph bug

- **Strategy:** Challenge the Evidence
- **Investigation:** Imported the tables and diffed all 162 entries against a canonical map derived from `unicodedata` names over U+2500–U+257F; read `yuio/theme.py:1852-1940`, `:539`; ran `git log -S` and `git show 41a7092:yuio/theme.py`. Re-verified directly.
- **Result:** **Partially Refuted.** The bit encoding, the spot-checked glyphs, and the `__all__` export survive; three claims do not.
- **Impact:** The tables hold 162 entries, not 217. That count is `3⁴ × 2`, complete coverage, a more useful fact than the wrong count. `ALT_STYLE` reinterprets the per-direction code `3` as double rather than heavy; code `1` stays light, so `0x1D0` is `╙`. `theme.py:1893` binds `0x03C` to `┎`, but `0x03C` decodes as east-heavy plus south-heavy and must be `┏`; `┎` is already bound at `0x01C`. A systematic diff found this as the only true mismatch among 162 entries. Most consequentially, commit `41a7092` introduced the tables *together with* a full `Theme.table_drawing_symbols` accessor system, which commit `0e08917` deleted a month later. So re-introducing an accessor is re-opening a decision, not filling a gap.

### V6: The narrow-terminal case contradicts the codebase's own convention

- **Strategy:** Challenge the Recommendation
- **Investigation:** Read `yuio/parse.py:6091-6095`, `yuio/cli.py:3316-3334`, `yuio/term.py:417-450`, `yuio/theme.py:814`, `yuio/string.py:2292`, `yuio/io.py:734-744`, `test/conftest.py:1250-1279`.
- **Result:** **Confirmed as a gap.** The anchors are accurate; the recommendation did not reconcile with them.
- **Impact:** yuio's established answer to "too narrow" is not to overflow. It is to emit nothing (`parse.py:6094` returns an empty string below width 10), or to degrade to a narrow layout (`cli.py:3334` switches at width 50). Overflow also trips the widget test harness, which raises rather than diffs on unequal row widths. Separately, calling the non-TTY fallback width "fixed 80" was wrong: `fallback_width` is a documented, themeable, config-loadable attribute. The recommendation now requires an explicit case-1 policy, and the source entry was corrected.

### V7: The claim that padding and truncation are missing was a half-truth

- **Strategy:** Challenge the Evidence
- **Investigation:** Enumerated the public surface of `ColorizedString`; read `yuio/string.py:1576-1627` and its call sites; executed `percent_format`.
- **Result:** **Partially Refuted.**
- **Impact:** `_apply_format` is private but reachable through the public `percent_format`, and it is genuinely cell-correct: `'[%-6s]' % '日本'` pads to width 8, and `'[%.4s]' % '日本語x'` truncates to width 6. What is missing is an ergonomic method, not the machinery. The other half of the claim survives: `wrap(w, overflow="…")` is not a truncation primitive. This lowers the implementation estimate and removes a stated blocker.

### V8: The options list omitted the choice three surveyed libraries made, and framed a plug-in as a rival

- **Strategy:** Challenge the Options Framing
- **Investigation:** Cross-read the Results narrative against the options list and against A52's description of tabled's pluggable cut-priority.
- **Result:** **Partially Refuted.**
- **Impact:** "Natural widths plus caller-supplied caps" is the behaviour of three of ten surveyed implementations, the largest single bloc, and it needs the least new machinery in exactly the subsystem identified as the blocker. Yet it appeared only in the narrative. It is now O0, rejected on the record. O6 is not an alternative to O4 but a priority function inside it, which both lowers its cost and defuses the golden-file objection; O6 and step 4 were reframed accordingly. On the charge that the framing smuggled in the user's proposed answer: acquitted, because the report adopts O1's skeleton and rejects O1's squeeze rule, which is a genuine falsification attempt. "Ship slack reclamation disabled" was judged dead code by another name, and step 7 was rewritten to defer it while keeping the factored-out height oracle.

### V9: One artifact was laundering corroboration, one is a single point of failure, one was over-generalised

- **Strategy:** Challenge the Evidence-Gathering Integrity
- **Investigation:** Traced each "corroborated by" edge to its ancestor; ran the discount test individually on A24, A33, A44, A53 and A5.
- **Result:** **Partially Refuted.**
- **Impact:** A29 was correctly flagged as machine-generated from the same file as A24, then cited alongside it in formatting that read as two-source support; all its inline citations were removed. The discount test shows the recommendation survives losing A24, A33, A53 or A5 individually. But **discounting A44 leaves the span step with no terminal-side evidence**, only an obsolete draft, so calling it "not load-bearing" was a categorisation dodge. The evidence basis now says so plainly. A35 supports only that comfy-table shipped those defects, not a universal claim about the medium, and was narrowed. No prompt-injection signature was found: all web sources are raw source files, W3C specs, man pages or papers, and the strongest sources actively undercut the recommendation. The negative results and the unresolved conflict between A17 and A18 were judged honestly represented and were left as they stood.

### V10: The remaining codebase anchors are accurate

- **Strategy:** Challenge the Evidence
- **Investigation:** Read each cited range for behaviour rather than existence, executing or tracing where the claim was behavioural: A56, A61, A62, A64, A65, A66, A70, A74, A75.
- **Result:** **Confirmed.**
- **Impact:** `doc.Formatter`'s output list is written at exactly one site and never mutated after append, so the streaming claim is exact rather than merely plausible. The widget `layout`/`draw` contract is stronger than described: `draw` is guaranteed a frame height inside the returned range. The test harness is stricter than described: it raises on unequal row widths rather than producing a diff. `line_width` is confirmed as the only character-width primitive in the package. Two incidental test-harness bugs were noted in passing (a height-check loop listing `colors` twice and never checking `urls`, and a mislabelled width in an error message); neither affects this report.

### Six edits the validation forced

The recommendation survives, but not as written. Six changes were applied:

1. A new step 0, fix the wrapper before anything else, plus a post-wrap width assertion (V1).
2. Step 3 now tests effective minimums rather than content minimums (V4).
3. The squeeze-rule justification was replaced with the measured trade-off, and the Summary now records that the two rules coincide on realistic data (V2).
4. The A29 citations were removed as non-independent (V9). The convergence claim between water-filling and levelling was first deleted on V3's evidence, then **restored and generalised** when V3 was itself overturned: the two are the same algorithm, and both are the uniform-weight case of the flexbox freeze-and-retry loop (V3 correction, A76).
5. O0 was added and rejected on the record; O6 was reframed as a plug-in rather than a rival; step 7 was changed from "ship disabled" to "defer, but factor out the height oracle" (V8).
6. The A72 entry was corrected on count, `ALT_STYLE` semantics, the `0x03C` glyph bug, and provenance; A58 and A71 were corrected; case 1 now requires an explicit policy decision against yuio's existing convention (V5, V6, V7).

### Confidence: high on the structure, medium on the squeeze rule

- **Confidence:** High on the measurement model and the overall structure. Medium on the squeeze rule, which now rests on a measured comparison rather than an implementation head count. The two blocking defects found (V1, V4) were in the composite and its foundation, not in the choice of algorithm family.
- **Remaining risks:** The comparison numbers in V2 and V3 come from re-implementations of the sources rather than the sources themselves, run against synthetic corpora rather than real tables. They are directionally useful, not authoritative. The span rule (step 5) is untested and unreplicated: one implementation plus an obsolete draft. The wrapper fix in V1 was verified by in-process patching only, and some golden files in `test/regression_data/` almost certainly encode the current buggy output, so fixing it will churn them. A57, A60, A67, A69 and A73 were not independently verified; none is load-bearing. Finally, whether "shorter table" or "fewer wrapped columns" is the right objective for yuio is a taste judgment no evidence settles. CSS 2.1 says as much about its own algorithm (A1).

## Sources

| ID | Source | Link / location | Retrieved | Trust class | Summary (one line) | Evidence status |
|---|---|---|---|---|---|---|
| A1 | CSS 2.1 §17.5.2–17.5.3, table width and height algorithms | https://www.w3.org/TR/CSS21/tables.html | 2026-08-06 | web | Fixed and auto layout algorithms; declares itself non-normative for auto and leaves rowspan height undefined | corroborated by A2, A5 |
| A2 | CSS 2.2 §17.5.2.2, automatic table layout | https://www.w3.org/TR/CSS22/tables.html | 2026-08-06 | web | Same algorithm as A1, adding "generally requires no more than two passes" | corroborated by A1, A10 |
| A3 | CSS Table Module Level 3 (Working Draft, 2025-12-16) | https://www.w3.org/TR/css-tables-3/ | 2026-08-06 | web | Reverse-engineered successor with two-pass row layout; states "not yet ready for implementation" | corroborated by A4, A10 |
| A4 | css3-tables-algorithms (obsolete CSSWG draft) | https://drafts.csswg.org/css3-tables-algorithms/Overview.src.htm | 2026-08-06 | web | The most concrete published six-step auto layout, including explicit colspan distribution order | corroborated by A1, A5 |
| A5 | HTML 4.01 Appendix B.5.2, recommended autolayout algorithm | https://www.w3.org/TR/html401/appendix/notes.html | 2026-08-06 | web | The original three-case distribution with `min + d×W/D`; offers two colspan rules and endorses neither | corroborated by A1, A4 |
| A6 | CSS Box Sizing Level 3, intrinsic size definitions | https://www.w3.org/TR/css-sizing-3/ | 2026-08-06 | web | Defines min-content and max-content inline size in terms of soft wrap opportunities | corroborated by A5 |
| A7 | `tabularx` package documentation v2.12a | https://texdoc.org/serve/tabularx/0 | 2026-08-06 | web | Iterative trial-typesetting; refuses negative widths and overflows with a warning | single source (caveated) |
| A8 | `tabulary` package documentation v0.11 | https://ctan.math.washington.edu/tex-archive/macros/latex/contrib/tabulary/tabulary.pdf | 2026-08-06 | web | Widths proportional to natural longest entry with min/max clamps; spans can overflow the table | single source (caveated) |
| A9 | `longtable` package documentation v4.24 | https://texdoc.org/serve/longtable.pdf/0 | 2026-08-06 | web | Multi-pass convergence via `.aux`; documents TeX attributing a span's full width to its last column | single source (caveated) |
| A10 | Chrome for Developers, "TablesNG resolves 72 Chromium bugs" | https://developer.chrome.com/blog/tablesng | 2026-08-06 | web | Engine vendor calling the historical tables spec "incomplete and lacking detail" | corroborates A1, A2, A3 |
| A11 | Qt 6 Layout Management | https://doc.qt.io/qt-6/layout.html | 2026-08-06 | web | Size-hint allocation, stretch-factor surplus, min/max clamping, opt-in `heightForWidth()` | corroborated by A12, A13, A14 |
| A12 | GTK 4 `GtkWidget` height-for-width geometry | https://docs.gtk.org/gtk4/class.Widget.html | 2026-08-06 | web | Two-pass sizing: measure width first, then height contextual to that width | corroborated by A11, A14 |
| A13 | Java SE 21 `java.awt.GridBagLayout` | https://docs.oracle.com/en/java/javase/21/docs/api/java.desktop/java/awt/GridBagLayout.html | 2026-08-06 | web | Weighted surplus distribution over min sizes; zero weight means no expansion at all | corroborated by A11 |
| A14 | MDN, controlling ratios of flex items | https://developer.mozilla.org/en-US/docs/Web/CSS/Guides/Flexible_box_layout/Controlling_flex_item_ratios | 2026-08-06 | web | Growth proportional to `flex-grow`; shrink proportional to `flex-shrink × basis`, floored at min-content | single source (caveated, see A15) |
| A15 | Negative result: CSS Flexbox §9.7 primary text not retrievable | https://www.w3.org/TR/css-flexbox-1/#resolve-flexible-lengths | 2026-08-06 | web | Five fetches across three URLs all truncated before section 9; the spec's own text was never reached | negative result — **superseded by A76**, which reaches the step text through an implementation that transcribes it |
| A16 | Gange, Marriott, Moulder, Stuckey, "Optimal Automatic Table Layout" | https://people.eng.unimelb.edu.au/pstuckey/papers/complete-table-2011.pdf | 2026-08-06 | web | Formalises the problem; per-cell configuration counts; corpus of tables HTML's algorithm lays out too tall | corroborated by A17, A18, A19 |
| A17 | Bilauca et al., "Automatic Minimal-Height Table Layout" (INFORMS JoC) | https://people.eng.unimelb.edu.au/pstuckey/papers/ijor15.pdf | 2026-08-06 | web | NP-hardness with text; Gecko layouts "far from the most compact"; surveys greedy and LP heuristics | corroborated by A16, A19 |
| A18 | Marriott, Moulder & Hurst, "HTML automatic table layout", ACM TWEB 7(1) 2013 (abstract only) | https://dl.acm.org/doi/10.1145/2435215.2435221 (403); ResearchGate landing page | 2026-08-06 | web | Greedy height-per-width heuristic "significantly more compact" than HTML's rule | partially corroborated by A16, A17; conflicts with A17 on the direction of the greedy walk |
| A19 | Anderson & Sobti, "The Table Layout Problem", SCG '99 (citation + abstract) | ResearchGate landing page | 2026-08-06 | web | Proves table layout with text NP-complete even for restricted instances | corroborated by A16, A17 |
| A20 | Knuth & Plass, "Breaking paragraphs into lines" (1981) | https://onlinelibrary.wiley.com/doi/abs/10.1002/spe.4380111102 | 2026-08-06 | web | Optimal line breaking by dynamic programming within a fixed measure; does not choose the measure | single source (caveated) |
| A21 | Badros, Borning & Stuckey, the Cassowary algorithm (TOCHI 2001) | https://constraints.cs.washington.edu/solvers/cassowary-tochi.pdf | 2026-08-06 | web | Incremental dual-simplex solver for linear constraints with strengths | corroborated in scope by A17 |
| A22 | CSS Grid Layout track sizing algorithm (structure only) | https://drafts.csswg.org/css-grid-2/#algo-track-sizing | 2026-08-06 | web | Table of contents confirms a normative "distributing extra space across spanned tracks" step; body not retrievable | evidence-limited |
| A23 | Negative result: no published spec for terminal table layout | WebSearch, 2026-08-06 | 2026-08-06 | web | Search surfaced only library implementations and character-width work | negative result, corroborated by A55 |
| A24 | rich — `rich/table.py` | https://raw.githubusercontent.com/Textualize/rich/master/rich/table.py | 2026-08-06 | web | Per-column (min,max) measurement; `_collapse_widths` levels widest toward second-widest; row height = max cell lines | measurement rule corroborated across A37–A51; the shrink rule corroborated by A41, A53 |
| A25 | rich — `rich/_ratio.py` | https://raw.githubusercontent.com/Textualize/rich/master/rich/_ratio.py | 2026-08-06 | web | `ratio_distribute`/`ratio_reduce`/`ratio_resolve` — a max-min-fair fixed-point loop | corroborated by A24, A33 |
| A26 | rich — `Text.__rich_measure__` in `rich/text.py` | https://raw.githubusercontent.com/Textualize/rich/master/rich/text.py | 2026-08-06 | web | min width = longest word, max width = longest line | corroborated conceptually by A48, A53 |
| A27 | rich — `rich/cells.py` | https://raw.githubusercontent.com/Textualize/rich/master/rich/cells.py | 2026-08-06 | web | Generated width table, ZWJ/VS16 tracking, grapheme-boundary chopping; no ANSI handling | single source (caveated) |
| A28 | rich — Tables documentation | https://rich.readthedocs.io/en/stable/tables.html | 2026-08-06 | web | Documents per-column `width`/`min_width`/`max_width`/`ratio`/`no_wrap` and table `expand` | corroborated by A24 |
| A29 | DeepWiki — rich Tables | https://deepwiki.com/Textualize/rich/4.1-tables | 2026-08-06 | web | Describes `_collapse_widths` as "leveling columns toward equal width" | **not independent** — machine-generated from the same file as A24; retained for the record, cited nowhere in Results, Options or the Recommendation (V9) |
| A30 | rich issue #3537 — column width measured from raw markdown | https://github.com/Textualize/rich/issues/3537 | 2026-08-06 | web | Markdown links size to raw `[text](url)` length, blowing out the column | single source (caveated) |
| A31 | rich issue #164 — "Implement 'colspan' for tables" | https://github.com/Textualize/rich/issues/164 | 2026-08-06 | web | Open feature request since 2020-07-21 | corroborated by A32 |
| A32 | rich discussion #3638 — cell merging | https://github.com/Textualize/rich/discussions/3638 | 2026-08-06 | web | Maintainer-community answer (2025-02): rich tables do not support colspan/rowspan | corroborates A31 |
| A33 | comfy-table — `src/utils/arrangement/dynamic.rs` | https://raw.githubusercontent.com/Nukesor/comfy-table/main/src/utils/arrangement/dynamic.rs | 2026-08-06 | web | Documented seven-step water-filling, plus `optimize_space_after_split()` slack reclamation with a ≥3-char threshold | corroborated by A25, A51 on the fair-share core; step 6 single-source |
| A34 | comfy-table — `src/utils/arrangement/mod.rs` | https://raw.githubusercontent.com/Nukesor/comfy-table/main/src/utils/arrangement/mod.rs | 2026-08-06 | web | Dispatch and inputs; `Disabled` is the fallback when table width is unknown | corroborates A33 |
| A35 | comfy-table — CHANGELOG | https://github.com/Nukesor/comfy-table/blob/main/CHANGELOG.md | 2026-08-06 | web | Three separate width defects, all producing tables wider than requested | single source (caveated — authoritative for its own bugs) |
| A36 | comfy-table — README | https://raw.githubusercontent.com/Nukesor/comfy-table/main/README.md | 2026-08-06 | web | Spanning cells listed under features that "will most likely not be added" | corroborated by A34 |
| A37 | tabulate — `tabulate/__init__.py` | https://raw.githubusercontent.com/astanin/python-tabulate/master/tabulate/__init__.py | 2026-08-06 | web | Per-column max visible width; dynamic width function (ANSI-stripping / wcwidth / len); no total-width fitting | corroborated by A40, A46 |
| A38 | prettytable — `src/prettytable/prettytable.py` | https://raw.githubusercontent.com/prettytable/prettytable/main/src/prettytable/prettytable.py | 2026-08-06 | web | Header-seeded widths; single-pass proportional scale to `max_table_width`, clamped at 1 | corroborated as a family by A48 |
| A39 | texttable — `texttable.py` | https://raw.githubusercontent.com/foutaise/texttable/master/texttable.py | 2026-08-06 | web | Round-robin one-char-per-column redistribution; raises when `max_width` is too low | corroborated by A33, A43 |
| A40 | terminaltables — `width_and_alignment.py` | https://raw.githubusercontent.com/Robpol86/terminaltables/master/terminaltables/width_and_alignment.py | 2026-08-06 | web | Exposes a per-column budget helper; implements no shrinking | corroborated by A37, A46 |
| A41 | lipgloss — `table/resizing.go` | https://raw.githubusercontent.com/charmbracelet/lipgloss/master/table/resizing.go | 2026-08-06 | web | Per-column min/max/median; expand shortest-first; three shrink passes ending in widest-first | corroborated by A24, A51 |
| A42 | lipgloss — `table/table.go` | https://raw.githubusercontent.com/charmbracelet/lipgloss/master/table/table.go | 2026-08-06 | web | Consumes computed widths/heights; truncates with `…` when wrapping is off; no span structures | corroborates A41 |
| A43 | tablewriter — `tablewriter.go` | https://raw.githubusercontent.com/olekukonko/tablewriter/master/tablewriter.go | 2026-08-06 | web | Equal division of `MaxWidth` by column count; extensive horizontal/vertical/hierarchical merge tracking | corroborated by A33, A39 on equal division |
| A44 | cli-table3 — `src/layout-manager.js` | https://raw.githubusercontent.com/cli-table/cli-table3/master/src/layout-manager.js | 2026-08-06 | web | Baseline from non-spanning cells, then even shortfall distribution over editable spanned columns; one generic function for both axes | single source (caveated) within terminal renderers; shape matches A4 |
| A45 | cli-table3 — `src/utils.js` | https://raw.githubusercontent.com/cli-table/cli-table3/master/src/utils.js | 2026-08-06 | web | ANSI-stripping `strlen` over `string-width`; SGR-preserving truncation | corroborated by A46 |
| A46 | JS `table` (gajus) — `calculateMaximumColumnWidths.ts` | https://raw.githubusercontent.com/gajus/table/master/src/calculateMaximumColumnWidths.ts | 2026-08-06 | web | Per-column max via `string-width`, skipping spanning cells; no total-width fitting | corroborated by A47, A37, A40 |
| A47 | JS `table` (gajus) — README | https://raw.githubusercontent.com/gajus/table/master/README.md | 2026-08-06 | web | Column width defaults to max cell width; word wrap opt-in; no terminal-width fitting documented | corroborates A46 |
| A48 | pandoc — `Writers/Markdown/Table.hs` | https://raw.githubusercontent.com/jgm/pandoc/main/src/Text/Pandoc/Writers/Markdown/Table.hs | 2026-08-06 | web | Relative widths as a scaling factor; per-column `minCharsNeeded` avoids breaking words and can exceed the target width | single source (caveated); corroborates A26 |
| A49 | `column(1)` man page (util-linux) | https://man7.org/linux/man-pages/man1/column.1.html | 2026-08-06 | web | Headers never wrapped and set the column minimum; `--table-noextreme` on by default for the last column | corroborated by A51 |
| A50 | util-linux — `text-utils/column.c` | https://raw.githubusercontent.com/util-linux/util-linux/master/text-utils/column.c | 2026-08-06 | web | Per-character `wcwidth` skipping ANSI escapes; all width computation delegated to libsmartcols | corroborated by A51 |
| A51 | libsmartcols — `src/calculate.c` | https://raw.githubusercontent.com/util-linux/util-linux/master/libsmartcols/src/calculate.c | 2026-08-06 | web | Per-column mean and standard deviation; seven-stage reduction sorted by `avg + 3σ`; zero-width columns hidden | corroborated as a family by A41, A49 |
| A52 | tabled — `settings::peaker` docs (0.20.0) | https://docs.rs/tabled/0.20.0/tabled/settings/peaker/index.html | 2026-08-06 | web | Pluggable cut-priority: max, min, none, left, right | corroborated by A53 |
| A53 | tabled — `settings/width/wrap.rs` | https://raw.githubusercontent.com/zhiburt/tabled/master/tabled/src/settings/width/wrap.rs | 2026-08-06 | web | Decrement-by-one loop terminating on target reached or all columns at minimum | corroborates A52; converges with A24, A41 |
| A54 | tabled — `settings::span` docs (0.20.0) | https://docs.rs/tabled/0.20.0/tabled/settings/span/index.html | 2026-08-06 | web | `ColumnSpan`/`RowSpan` exist; the width fold-back rule is not documented | single source (caveated) |
| A55 | Negative result: no terminal renderer minimises table height | WebSearch, 2026-08-06 | 2026-08-06 | web | Every height-minimising hit came from browser, GUI or OR literature, none from terminal renderers | negative result, corroborates A23 |
| A56 | yuio — `line_width()` | `yuio/string.py:328-378` | n/a | codebase | Single pure-stdlib width primitive; East Asian W/F count 2, combining and control categories count 0; not grapheme-aware by documented decision | codebase anchor |
| A57 | yuio — control-character normalisation | `yuio/util.py:54-57`, `yuio/widget.py:939` | n/a | codebase | Control chars translated to spaces before display, which is why the ASCII width fast path is sound; raw ANSI in a `str` is mangled, never interpreted | codebase anchor |
| A58 | yuio — `ColorizedString` | `yuio/string.py:604-1317`, `:1576-1627` | n/a | codebase | Parts-list styled string with `width`, `splitlines`, `wrap`, `indent`, concatenation; no public slice and no ergonomic truncate/pad, but the wide-char-aware `_apply_format` is reachable through the public `percent_format` (V7) | codebase anchor |
| A59 | yuio — `ColorizedString.wrap()` and `_TextWrapper` | `yuio/string.py:1106-1181`, `:1825-2188` | n/a | codebase | Custom wrapper (stdlib `textwrap` unused): wide-char aware, preserves colors and links across breaks, hanging indents, no-wrap regions, overflow ellipsis. **Defect: returns lines wider than the requested width for multi-space runs** (`:1951-1955`) (V1) | codebase anchor |
| A60 | yuio — `Wrap` colorable | `yuio/string.py:3809-3922` | n/a | codebase | The one existing example of reducing an inner width by an indent and re-rendering content into it | codebase anchor |
| A61 | yuio — `doc.Formatter` | `yuio/doc.py:185-584` | n/a | codebase | Streaming line-by-line renderer with an indent stack and class-name dispatch; never measures a block or revisits emitted lines | codebase anchor |
| A62 | yuio — no table node, tables unsupported | `yuio/doc.py:591-1010`, `yuio/md.py:11`, `yuio/rst.py:11` | n/a | codebase | AST has no Table/Row/Cell; both parsers document tables as unsupported and silently swallow them into a Paragraph | codebase anchor |
| A63 | yuio — CLI help two-column layout | `yuio/cli.py:3316-3668`, `yuio/widget.py:1712-1782` | n/a | codebase | Hard-coded `_ARGS_COLUMN_WIDTH = 26` with hanging indents and per-row overflow; no measurement or negotiation | codebase anchor |
| A64 | yuio — widget height-for-width protocol | `yuio/widget.py:1462-1487`, `:2608-2617` | n/a | codebase | `layout(rc) -> (min_h, max_h)` reading width from the frame; `Text.layout` caches the wrap keyed on width | codebase anchor |
| A65 | yuio — `VerticalLayout` min/max distribution | `yuio/widget.py:2398-2524` | n/a | codebase | Distributes a constrained dimension across children by a single scale factor, accumulating in float to avoid rounding drift — vertical axis only | codebase anchor |
| A66 | yuio — `Grid` widget | `yuio/widget.py:3442-3860` | n/a | codebase | Uniform column width from max natural item width, single-line cells, pagination; no per-column negotiation | codebase anchor |
| A67 | yuio — `Hr` decoration tiling | `yuio/string.py:3963-4207` | n/a | codebase | Tiles start/middle/end decorations to an exact cell width, dropping caps that do not fit; seven-slot per-weight border vocabulary | codebase anchor |
| A68 | yuio — code renderer truncation | `yuio/parse.py:6082-6209` | n/a | codebase | Width-aware bidirectional trimming with ellipses, and an explicit refusal to render below width 10 | codebase anchor |
| A69 | yuio — `RenderContext` canvas | `yuio/widget.py:461-1348` | n/a | codebase | Character-grid canvas with clipping frames, diffed against the previous frame; wide chars occupy leading cell plus fillers | codebase anchor |
| A70 | yuio — non-widget output is line-streamed | `yuio/io.py:2600-2742`, `:4700-4777` | n/a | codebase | Ordinary `yuio.io` output never touches `RenderContext`; it is a list of escaped strings written to a stream | codebase anchor |
| A71 | yuio — width resolution and fallback | `yuio/term.py:417-450`, `yuio/theme.py:814-819`, `yuio/string.py:2292`, `yuio/io.py:734-744` | n/a | codebase | `$COLUMNS` → `os.get_terminal_size` → theme `fallback_width`, which defaults to 80 but is a documented, themeable, config-loadable attribute — not a fixed constant (V6); width clamped to ≥1; `ReprContext` has no height | codebase anchor |
| A72 | yuio — `TableJunction` and box-drawing symbol tables | `yuio/theme.py:1852-1940`, exported at `:539` | n/a | codebase | Two-bits-per-direction junction encoding with 162-entry Unicode and ASCII tables (complete coverage of `3⁴ × 2`); one wrong glyph at `:1893`; the accessor API shipped alongside it in `41a7092` was deleted in `0e08917` (V5) | codebase anchor |
| A73 | yuio — theme decorations and color paths | `yuio/theme.py:779-794`, `:821-849`, `:976-985` | n/a | codebase | Parallel Unicode/ASCII decoration maps selected by `term.is_unicode`, missing key returns `""`; colors resolved by `location:context` path with prefix inheritance | codebase anchor |
| A74 | yuio — renderer testing conventions | `test/conftest.py:1223-1300`, `test/test_doc.py:8-13`, `test/conftest.py:267-270` | n/a | codebase | `pytest-regressions` golden files (AST dump + rendered text) for document renderers; `RcCompare` screen-grid assertions enforcing equal `line_width` per row | codebase anchor |
| A76 | taffy — `src/compute/flexbox.rs`, `resolve_flexible_lengths` | https://raw.githubusercontent.com/DioxusLabs/taffy/main/src/compute/flexbox.rs | 2026-08-06 | web | An independent flexbox implementation whose comments transcribe CSS Flexbox §9.7 step by step: freeze zero-factor items, loop while unfrozen items remain, distribute free space proportional to the flex grow factor or the scaled flex shrink factor (`flex-shrink × inner flex base size`), clamp each non-frozen item by its min and max main size, then freeze min violators when total violation is positive and max violators when negative | corroborates A14; supersedes the A15 negative result |
| A75 | yuio — prior-work sweep | changelog, `docs/`, `examples/`, `SKILLS_PLAN.md`, git log, branches, stashes | n/a | codebase | No table, grid, or column-layout work anywhere beyond A72 and the option `Grid` widget | codebase anchor (negative) |

### A5: HTML 4.01 Appendix B.5.2, recommended autolayout algorithm — recommendation-bearing

- **Link / location:** https://www.w3.org/TR/html401/appendix/notes.html
- **Retrieved:** 2026-08-06
- **Trust class:** web (primary specification, non-normative appendix)
- **Summary:** The original published auto-layout algorithm and the source of the structure this recommendation adopts. Per cell, "The maximum width is given by the widest line… The minimum width is given by the widest text element (word, image, etc.)". Column min and max aggregate from constituent cells. Distribution has three cases: minimum width exceeds available space, so assign minimums and allow scrolling; maximum width fits, so assign maximums; otherwise with `W` = available − minimum table width and `D` = maximum − minimum table width, assign each column `min + (d × W / D)`. For column-spanning cells it deliberately offers two rules without endorsing either — apportion evenly, or weight by the unspanned cells.
- **Evidence status:** corroborated by A1, A4

### A1: CSS 2.1 §17.5.2–17.5.3 — recommendation-bearing

- **Link / location:** https://www.w3.org/TR/CSS21/tables.html
- **Retrieved:** 2026-08-06
- **Trust class:** web (primary specification)
- **Summary:** Defines both fixed and automatic table layout, restating the min-content/max-content model. It is the primary evidence for the *limits* of the CSS approach rather than for adopting it wholesale: it says "CSS does not define an 'optimal' layout for tables since, in many cases, what is optimal is a matter of taste" and "User agents may use any algorithm they wish… except when the 'fixed layout algorithm' is selected." On column spans it says only to "increase the minimum widths of the columns it spans so that together, they are at least as wide as the cell", with no apportionment rule. On heights it states that CSS 2.1 "does not specify how cells that span more than one row affect row height calculations except that the sum of the row heights involved must be great enough to encompass the cell."
- **Evidence status:** corroborated by A2, A5

### A24: rich — `rich/table.py` — recommendation-bearing

- **Link / location:** https://raw.githubusercontent.com/Textualize/rich/master/rich/table.py
- **Retrieved:** 2026-08-06
- **Trust class:** web (primary source code)
- **Summary:** The reference implementation of the recommended squeeze rule, and of its termination hazard. `_measure_column` returns a `(min, max)` Measurement per column, taking the max over all cells, with fixed-width columns short-circuiting. `_calculate_column_widths` gives fixed columns their max, then distributes leftover to columns carrying a `ratio`. `_collapse_widths` performs the shrink: it finds the widest and second-widest *wrappable* column — the test is `width is None and not no_wrap`, which is where the per-column shrinkable flag lives — and reduces the widest toward the second-widest, looping `while total_width and excess_width > 0`. Its `break` on `not any(ratios) or not column_difference` is the evidenced path by which the loop exits with the table still over budget. Row height is `max(len(cell) for cell in cells)` after rendering each cell to lines.
- **Evidence status:** the measurement rule corroborated across A37, A38, A39, A40, A41, A44, A46, A48, A51; the shrink rule corroborated by A41 and A53. A29 is *not* counted as corroboration — it is machine-generated from this same file (V9).

### A33: comfy-table — `src/utils/arrangement/dynamic.rs` — recommendation-bearing

- **Link / location:** https://raw.githubusercontent.com/Nukesor/comfy-table/main/src/utils/arrangement/dynamic.rs
- **Retrieved:** 2026-08-06
- **Trust class:** web (primary source code, algorithm documented in in-source comments)
- **Summary:** The most explicitly documented allocator found, and the source of the optional slack-reclamation pass. Its seven steps: subtract borders, padding and fixed columns from the budget; enforce lower-boundary constraints; find columns needing less than the *average* remaining space; fix those and redistribute their surplus; repeat until no column fits below average; run `optimize_space_after_split()`, which simulates splitting text at delimiters and, if the longest resulting line saves at least 3 characters, fixes the column to that smaller width and frees the slack; then split what remains evenly with the remainder going to the first columns. Termination: no remaining columns, average is zero, or no column fits below average; the split-optimisation loop stops when no column yields a 3-character saving.
- **Evidence status:** the fair-share core corroborated by A25 and A51; step 6 (slack reclamation) single source (caveated)

### A53: tabled — `settings/width/wrap.rs` — recommendation-bearing

- **Link / location:** https://raw.githubusercontent.com/zhiburt/tabled/master/tabled/src/settings/width/wrap.rs
- **Retrieved:** 2026-08-06
- **Trust class:** web (primary source code)
- **Summary:** The source of the recommended two-condition termination rule. `decrease_widths` is a `while width != total_width` loop that asks a pluggable `Peaker` which column to cut, decrements it by exactly 1, and records columns that hit their `min_widths` (derived from content). It terminates when the target is reached **or every column is at its minimum** — the explicit second condition that rich lacks. Only after widths are final does it wrap each cell, accounting for padding.
- **Evidence status:** corroborates A52; converges with A24, A41

### A44: cli-table3 — `src/layout-manager.js` — recommendation-bearing

- **Link / location:** https://raw.githubusercontent.com/cli-table/cli-table3/master/src/layout-manager.js
- **Retrieved:** 2026-08-06
- **Trust class:** web (primary source code)
- **Summary:** The only readable span-resolution algorithm among terminal renderers, and the source of the recommended span rule. Non-spanning cells set the per-column baseline: `result[cell[x]] = Math.max(result[cell[x]] || 0, cell[desiredWidth] || 0, forcedMin)`. For a spanning cell it sums the spanned columns plus separators, counts the `editableCols` (those without a fixed width), and if demand exceeds the existing total distributes `dif = Math.round((cell[desiredWidth] - existingWidth) / editableCols)` to each editable column until satisfied. Decisively, `makeComputeWidths` is one generic function parameterised over `(colSpan, desiredWidth)` and `(rowSpan, desiredHeight)`, so row spans are computed by the identical code path.
- **Evidence status:** single source (caveated) within terminal renderers; its ordering matches A4's independent formulation

### A59: yuio — `ColorizedString.wrap()` and `_TextWrapper` — recommendation-bearing

- **Link / location:** `yuio/string.py:1106-1181` (public API), `yuio/string.py:1825-2188` (engine)
- **Retrieved:** n/a
- **Trust class:** codebase (trusted current-state anchor)
- **Summary:** Supplies the "height of this cell at width `w`" oracle every candidate algorithm needs, at no additional cost — once a defect is fixed. `wrap(width, *, preserve_spaces, preserve_newlines, break_long_words, break_long_nowrap_words, overflow, indent, continuation_indent) -> list[ColorizedString]` returns wrapped lines, so the height is `len(...)`. The engine is hand-written — stdlib `textwrap` is not used anywhere in the package — and accumulates `line_width(c)` per character, so it is correct for wide characters. Colors and links are re-seeded on each new line. Words longer than the width are hard-split when `break_long_words` is set; when the width is too small to fit even one character it forces a single-character head rather than looping forever, so it can exceed the requested width but cannot hang. **The defect:** `_append_space` at `:1951-1955` emits *n* spaces while crediting 1 to the running line width, so any text with a run of two or more spaces produces lines wider than the requested width — `ColorizedString("Done.  Next step here").wrap(20)` returns a single line of width 21 (V1, verified directly).
- **Evidence status:** codebase anchor

### A72: yuio — `TableJunction` and box-drawing symbol tables — recommendation-bearing

- **Link / location:** `yuio/theme.py:1852-1940`, exported at `yuio/theme.py:539`
- **Retrieved:** n/a
- **Trust class:** codebase (trusted current-state anchor)
- **Summary:** The border-drawing characters for a table already exist, but as the residue of an API that was deliberately removed. `TableJunction` is an `IntFlag` assigning two bits per compass direction (`0` absent, `1` light, `3` heavy) plus an `ALT_STYLE` bit, with a `__repr__` rendering flags as e.g. `<TableJunction nEsW->`. `ALT_STYLE` reinterprets the code `3` as *double* rather than heavy while leaving code `1` light, so `0x1D0` is `╙` — double upward, single rightward. Two dictionaries keyed by the raw flag integer follow, `_TABLE_SYMBOLS_UNICODE` and `_TABLE_SYMBOLS_ASCII`, each with **162** entries over an identical key set — `3⁴ × 2`, complete coverage. Spot-checks confirm the encoding: `0x055` → `┼`, `0x0FF` → `╋`, `0x1FF` → `╬`, `0x014` → `┌`. One entry is wrong: `:1893` binds `0x03C` to `┎`, but that code decodes as east-heavy plus south-heavy and must be `┏`, and `┎` is already correctly bound at `0x01C`. Nothing constructs a `TableJunction` and nothing indexes either table; there is no `Theme.get_table_symbol()` accessor to match `get_msg_decoration`; there are no tests and no documentation, and it is in `__all__` only because a public-exports test requires it. Commit `41a7092` (2025-11-25) introduced the tables together with a complete `Theme.table_drawing_symbols` system — per-class override tracking, `set_table_drawing_symbol`, and wiring in `DefaultTheme` — and commit `0e08917` ("Full data in repr context", 2025-12-22) deleted that system while leaving the tables in place.
- **Evidence status:** codebase anchor

### A61: yuio — `doc.Formatter` — recommendation-bearing

- **Link / location:** `yuio/doc.py:185-584`
- **Retrieved:** n/a
- **Trust class:** codebase (trusted current-state anchor)
- **Summary:** Establishes the constraint that shapes where a table layout pass can live. `format(node) -> list[ColorizedString]` renders against a single fixed width plus a stack of `(indent, continuation_indent)` pairs; every leaf calls `.wrap(self.width, indent=…, continuation_indent=…)` and appends to an output list. Nodes dispatch by class name via `getattr(self, f"_format_{node.__class__.__name__}")`, which is how `yuio.cli` already extends it. The renderer is purely streaming: it never renders into a box of width `W` and reports a height, never positions content horizontally beyond a left indent, and never revisits emitted lines. Its one measure-then-pad precedent is `_format_List`, which computes `max_marker_width` across a list's markers before padding them.
- **Evidence status:** codebase anchor

### A16: Gange, Marriott, Moulder, Stuckey — "Optimal Automatic Table Layout" — recommendation-bearing

- **Link / location:** https://people.eng.unimelb.edu.au/pstuckey/papers/complete-table-2011.pdf
- **Retrieved:** 2026-08-06
- **Trust class:** web (primary, peer-reviewed paper)
- **Summary:** The evidence for the recommendation's stated limitation. It formalises table layout as finding column widths and row heights minimising total height subject to each cell taking one of its discrete minimal configurations, spanned columns being wide enough, spanned rows tall enough, and total width within budget. It supplies the counting fact that makes heuristics tractable: for uniform-height text a cell with `W` line-break opportunities has at most `W` minimal configurations. Its corpus of more than 2000 tables was assembled specifically from tables "that were hard to solve in the sense that the standard HTML table layout algorithm did not find the minimal height layout", and Figure 1 prints Mozilla's layout beside the minimal-height layout of the same table. It cites Anderson and Sobti for NP-hardness.
- **Evidence status:** corroborated by A17, A18, A19
