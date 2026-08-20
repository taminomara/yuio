# Technical Notes: Table rendering for lazily-formatted strings

Companion to [../feature-specification.md](../feature-specification.md). These are mechanics that are load-bearing for a behavior the spec commits to — the behavioral statement is only correct because the mechanic works this way — and that are not discoverable from the code repository, because nothing implements them yet.

Sourced from `docs/research/table-layout-algorithm.md`, cited as `RR`. Each note lists the decisions it supports, the findings that shaped it, and the specification sections that link to it, so the three artifacts can be walked in either direction.

## T1: Column width selection

- **Context:** The spec commits to columns being sized from their content, to every rendered line having the same width, to that width never exceeding the width given, and to a caller never having to state a width. Those commitments together are only satisfiable by a specific class of sizing rule.
- **Technical detail:** **Chrome comes off first.** The outer border, the rulers that will actually be drawn — suppressed rulers do not count — and two padding widths per column are subtracted from the available width. What remains is the content budget, and only content competes for it. A stated column width measures content cells only ([D22](decision-log.md#d22-a-stated-column-width-measures-content-cells-only)), so it means the same thing whatever the padding and border settings are. Padding is one table-wide value ([D13](decision-log.md#d13-padding-is-one-table-wide-value-defaulting-to-a-single-space)), so the chrome cost is one multiplication rather than a per-column sum.

  Each competing column carries two measurements. Its **widest form** is its longest line if nothing wrapped. Its **narrowest form** is the smallest width at which wrapping the cell without breaking mid-word produces no line wider than that width. Compute it from the library's own wrapping rather than from a parallel rule, which is what makes the spec's identical-wrapping commitment true by construction.

  The table never breaks a word mid-way. That is what keeps a single-word heading from wrapping ([T3](#t3-what-keeps-a-single-word-heading-from-wrapping)) and what makes clipping the visible degradation rather than a word sawn in half ([D28](decision-log.md#d28-clipping-is-a-per-cell-guarantee-not-a-fallback-mode)). The consequence, stated plainly: **content with no interior break point floors its column at its full natural width, and below that it clips rather than wraps.** Measured — a nine-character wide-script string floors at 18 cells, a typical URL at 44. The library's word separator recognises whitespace, hyphens and em-dashes only, so wide-script text has no break point at all.

  That last part is a limitation of the shared wrapping primitive, not a table behaviour, and it is **out of scope for this feature** ([D34](decision-log.md#d34-wide-script-wrapping-is-a-wrapper-concern-not-a-table-concern)). If the primitive ever gains a wide-script break rule, tables improve with no change here.

  Columns with a stated width, or marked not to wrap, take their size and do not compete. Of the rest, the budget is shared by a loop that repeats until it settles: hand out the budget among the columns still in play, clamp each against its own narrowest and widest form, freeze any column that hit a limit and return its unused share, then repeat with what is left. It stops when no column violates a limit, or when every column in play sits at its narrowest.

  Three properties are load-bearing and easy to get wrong.

  **Limits are enforced inside the loop** by freezing on violation, never applied once before it begins. Applying them up front is what makes one surveyed implementation diverge from the ideal, and its own defect history records three width bugs of that shape (`RR` A33, A35, V3).

  **Termination tests both conditions.** Testing only the budget lets the loop exit with the table still over its width, which is a real exit path in another surveyed implementation (`RR` A24). But testing only the two stated conditions is equally wrong in the other direction: when every column has a stated width, the competing set is empty and both conditions hold vacuously while the total may still exceed the budget. The loop needs a post-condition — allocated widths plus chrome must not exceed the available width — and where it fails, [D23](decision-log.md#d23-below-the-structural-minimum-chrome-is-shed-in-a-stated-order) and [D31](decision-log.md#d31-a-stated-width-is-a-request-the-budget-overrides) say what gives.

  **Narrowest forms are not inviolable.** When their sum exceeds the budget, columns are not frozen at their narrowest with one column consuming everything. Every competing column is reduced toward one cell by the same uniform share, and clipping does the rest ([D28](decision-log.md#d28-clipping-is-a-per-cell-guarantee-not-a-fallback-mode)) — so a table of long file paths elides all of them rather than starving every other column. No column ever goes below one cell, which is the floor that stops an all-empty column from measuring zero and pushing the table over its stated width (a defect `RR` records as shipped and then fixed elsewhere — A35). Reducing below the narrowest form clips; it never breaks a word across lines.

  Sharing is uniform: every competing column gets an equal share. Two other rules produce different tables from the same data — sharing in proportion to how much each column can give, which is what document layout engines do, and sharing by a caller-supplied weight. All three are the same loop with a different weight, but **the weight is not built in any form**, not even as an unexposed parameter; it is deferred with a reopening trigger. Measured over 593 synthetic tables, uniform sharing produces tables about one row taller than proportional sharing and buys columns that never wrap at all — a mean of 0.71 fully unwrapped columns against 0.02. On realistic data, where most columns have one natural width and only one column stretches, the two rules give identical results. Those numbers come from `RR`'s own re-implementation of both rules over a synthetic corpus (V2), which `RR` marks as directionally useful rather than authoritative; the pick does not depend on their precision, only on their sign.

  Widths are whole cells, and the remainder from an uneven division goes to the leftmost competing columns, because the same table must render identically twice ([D33](decision-log.md#d33-widths-are-whole-cells-and-the-remainder-is-deterministic)).
- **Supports decisions:** [D10](decision-log.md#d10-when-nothing-fits-clip-rather-than-overflow-refuse-or-restructure), [D13](decision-log.md#d13-padding-is-one-table-wide-value-defaulting-to-a-single-space), [D22](decision-log.md#d22-a-stated-column-width-measures-content-cells-only), [D23](decision-log.md#d23-below-the-structural-minimum-chrome-is-shed-in-a-stated-order), [D31](decision-log.md#d31-a-stated-width-is-a-request-the-budget-overrides), [D33](decision-log.md#d33-widths-are-whole-cells-and-the-remainder-is-deterministic)
- **Driven by findings:** F2, F3, F7, F11, F12, F14, F22, F24, F26, F42
- **Referenced in spec:** Primary flow, Deferred (YAGNI)

## T2: Junction appearance is derived, not authored

- **Context:** The spec commits to callers and themes describing borders as line weights and never as characters, and to rulers being settable per row and per column. Both depend on junctions being computed rather than named.
- **Technical detail:** Every junction is determined by the four edges meeting there — above, below, left, right — each absent or carrying a weight. The renderer reads those four and selects the one character depicting exactly that meeting. Because the four edges come from the row and column descriptions on either side, per-row and per-column rulers work with no extra machinery, and no combination of settings can produce an inconsistent corner.

  The available weights are light plus one strong family, and that is a property of the character repertoire rather than a design limit. Unicode's box-drawing block defines 50 junction characters mixing light with heavy and 18 mixing light with double, but **none at all** mixing heavy with double (counted from character names at synthesis; the only two names carrying both words describe dashed lines, not junctions). A junction where a heavy line meets a double line is undrawable, so any model permitting it would need an invented fallback. Which of the two strong families is in effect is a theme character choice ([D7](decision-log.md#d7-border-appearance-comes-from-the-theme-with-a-per-table-override)), not a per-table one.

  The existing repertoire covers the encoding space completely — 162 entries, every combination of four edges at three weights each, times two families. **One entry is wrong:** the corner where a heavy line turns down and right is bound to the character for a heavy line meeting a light one, and that character is already correctly bound elsewhere. This is the only mismatch among all 162 (`RR` A72, V5).

  The repertoire's provenance matters for planning, not for behavior: `RR` V5 records that these tables arrived together with a full accessor system which was deliberately deleted a month later, leaving the tables behind. Restoring a way to select a character from a set of weights therefore re-opens a decision rather than filling a gap, which is what the spec's Open item 2 carries.

  That single wrong entry determines how junctions must be checked. Comparing rendered output against a stored sample of what the implementation produced would record the wrong character as expected, since the sample and the implementation share the same faulty source. The check needs the weight-to-character mapping stated independently of the lookup under test, plus small tables built to realise each combination. Nothing else would have caught this entry, and nothing else can support the claim that no combination produces an inconsistent corner.

  Plain-character substitutes are one cell wide, so substituting them changes neither line count nor any line's width — only weight distinctions are lost. That is what makes the spec's line-drawing-versus-plain equivalence a hard property rather than an approximation.
- **Supports decisions:** [D6](decision-log.md#d6-border-appearance-is-described-by-line-weights-not-by-glyphs), [D8](decision-log.md#d8-rulers-are-set-per-row-and-per-column-not-per-cell)
- **Driven by findings:** F20, F30, F40
- **Referenced in spec:** Terms, Primary flow, Deferred (YAGNI), Open items

## T3: What keeps a single-word heading from wrapping

- **Context:** The spec commits to headings behaving like any other content, with no special width rule. A reader would reasonably expect that to mean headings wrap and look broken, so the reason they do not needs recording — and the reason originally given here was wrong.
- **Technical detail:** The original argument was that no column is narrower than its longest unbreakable word, so a one-word heading cannot wrap. Review found this false as stated: the library's wrapping breaks long words by default, so under that policy no word is unbreakable and every column's narrowest form would be one cell.

  What actually holds it is the definition in [T1](#t1-column-width-selection). A column's narrowest form is the smallest width at which its cells wrap *without breaking mid-word*. A one-word heading has no interior break point, so that width is the whole heading, and the sharing loop never allocates below it. Mid-word breaking is therefore never reached through normal sharing. Where the budget forces a column below its narrowest form, the cell is clipped and marked rather than broken mid-word ([D28](decision-log.md#d28-clipping-is-a-per-cell-guarantee-not-a-fallback-mode)) — which is the visible, intentional degradation rather than a word split across lines.

  This has one consequence for how a table wraps compared with the library's standalone wrapping of the same text: standalone wrapping breaks long words by default, and a table does not. Everything else about the wrapping is the same at the same content width. The spec's Coordinations section states the exception, which it previously did not (F35).

  This still differs from the practice of two surveyed tools, which floor a column at its heading's full width regardless of word count (`RR` A49, A51). The two agree for every single-word heading and part only for multi-word headings, where the general rule floors at the longer word and theirs at the full label. That difference is a preference about whether labels may wrap.

  One caveat on the alternative the original note recommended: marking a column not to wrap does not merely protect a label, it withdraws the column from sharing entirely, so in a narrow table that column keeps its full width while others are squeezed and clipped. It is not equivalent to a floor and should not be recommended as if it were free.
- **Supports decisions:** [D4](decision-log.md#d4-no-special-minimum-width-for-heading-text)
- **Driven by findings:** F7, F35, F37
- **Referenced in spec:** Coordinations, Edge cases and failure modes

## T4: Width-sensitive content must be given its width

- **Context:** The spec commits to cells accepting anything the library can print, including another table, and to every line of the result having the same width. Those two are only compatible if width-sensitive content is handed its width rather than reflowed after the fact.
- **Technical detail:** Content divides into two kinds. Plain text can be rendered and then wrapped to any width. Content that lays itself out — a table, formatted text, a highlighted snippet, a rule — produces a block whose lines are already positioned, and re-wrapping that block folds its lines and destroys it. A nested table's borders sit at fixed offsets; wrapping the rendered block at a narrower width breaks every one of them.

  The library already distinguishes these: its wrapping construct renders inner content *at* a reduced width and marks the result, rather than rendering and then wrapping (`RR` A60). Tables must do the same, giving each cell its column's content width.

  This creates a circularity, because a column's two measurements are defined over rendered text while width-sensitive content only renders once it is given a width. **There is no unconstrained width to measure at.** Probing at a large sentinel is not merely inelegant, it is unsafe: content that fills whatever it is given will materialise it, and a rule that measures at infinity allocates without bound ([D35](decision-log.md#d35-width-sensitive-content-is-probed-at-two-bounded-widths)).

  Measure at two bounded widths instead — the content budget, which is the most any single column can receive, and the narrowest width worth considering. Content that flexes with the width it is given yields a genuinely different pair — a rule measures 1 at the narrow probe and the full budget at the wide one. Content with a fixed natural width yields the same value twice, which correctly reports that it has no preference: a highlighted snippet measures its own width at both probes, because reflowing code is not something the table may do. Then re-render each cell at its final allocated width, which [D27](decision-log.md#d27-cells-are-rendered-at-a-width-not-wrapped-afterwards) requires anyway — so a measurement imprecision distorts *sharing* without corrupting *output*, and the width invariant holds either way. Nested tables make tiny budgets routine rather than exotic, since an inner table's whole budget is one outer column's content width.

  Independently, content that lays itself out is returned *intact* when it exceeds the width it was given — a nineteen-cell block asked to fit five comes back nineteen wide, verified by execution during review and again at synthesis. This is why clipping is a per-cell guarantee applied in every table rather than a mode entered when the budget runs out ([D28](decision-log.md#d28-clipping-is-a-per-cell-guarantee-not-a-fallback-mode)): without it, a cell holding a highlighted snippet overflows its column in a table that fits comfortably.
- **Supports decisions:** [D27](decision-log.md#d27-cells-are-rendered-at-a-width-not-wrapped-afterwards), [D28](decision-log.md#d28-clipping-is-a-per-cell-guarantee-not-a-fallback-mode)
- **Driven by findings:** F5, F6, F32
- **Referenced in spec:** Primary flow, Edge cases and failure modes
