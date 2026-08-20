# Implementation Iteration History: Table rendering

Companion to [../feature-implementation-plan.md](../feature-implementation-plan.md) and [implementation-decision-log.md](implementation-decision-log.md).

**Size:** medium — two modules (`string.py`, `theme.py`), public API surface, no cross-service integration, no auth/PII, no data migration. Team cap 4–5, round cap 2.

**Team:** `project-manager` (coordinator/synthesiser), `junior-developer` (generalist), `software-architect` (class decomposition, module placement, theme boundary), `test-engineer` (test strategy).

---

## R1 — Parallel specialist review

**Specialists engaged:** `software-architect`, `test-engineer`, `junior-developer` — launched in parallel with domain-scoped briefs.

**New input provided:** the feature specification and its three companions; `.discovery-notes.md`; the committed API shape; and two baseline changes from commit `18cb1eb` — the wrapping width defect is fixed on `main`, and the wrong junction character `0x03C` is now `┏`, discharging spec Open item 1.

**Notable:** all three specialists verified load-bearing claims **by executing the library** rather than reasoning about it. Every finding marked *verified* below was produced by running code against `main`.

### Claim ledger

| # | Claim | Category | Specialists | State | Spec-maturity |
|---|---|---|---|---|---|
| C1 | T1's wide-script justification is factually false. `'日本語テキストです'.wrap(n, break_long_words=False)` returns one line of width 18 at any width — the tokenizer splits only on whitespace, hyphens and em-dashes, with no CJK rule. URLs floor a column at full natural width, the outcome T1 claims its definition avoids | T#-contradiction | software-architect | Evidenced (executed) | `T#-contradiction` |
| C2 | T4's "widest form is its natural width when unconstrained" is not safely computable. There is no unconstrained width; `ctx.str(Hr("x"), width=10**8)` materialises a 100,000,000-cell string in 29 ms. An `Hr` cell's widest form becomes the probe value, so it always wants more under T1's sharing | T#-contradiction | junior-developer | Evidenced (executed) | `T#-contradiction` |
| C3 | T4's "narrowest form is its own structural minimum" is not derivable through the generic seam. Every self-laying-out construct emits a no-wrap block, so measuring gives `min == max`. Affects six constructs, not just nested tables | T#-contradiction | software-architect | Evidenced (executed) | `T#-contradiction` |
| C4 | Both C2 and C3 resolve the same way — probe width-sensitive content at the parent's content budget, not at infinity — reached independently | convergence | software-architect, junior-developer | Evidenced | `T#-contradiction` |
| C5 | The spec never names the default column alignment. If the default is inferred, the default rendering path is blocked on Open item 4 and nothing ships; if left, everything below the alignment layer ships independently | ambiguity | software-architect | Evidenced (spec line 43 vs D5) | `spec-level` |
| C6 | Terms excludes row rulers from chrome ("everything that **consumes width**"); D23's ladder sheds row rulers **first**, recovering zero width. The first rung is a no-op and removes something Terms says is not chrome | ambiguity | junior-developer | Evidenced (spec L11 vs L69) | `spec-level` |
| C7 | The spec never says whether alignment applies per line of a cell or to the cell block as a whole. Per-line right-alignment destroys a pre-laid-out block — the exact failure T4/D27 exist to prevent, from the other direction | ambiguity | junior-developer | Anecdotal | `spec-level` |
| C8 | D24's rationale claims "both cheaper defaults remain one argument away", but the committed API has no such argument. `border=` covers the outer frame only; Terms keeps border and ruler separate. A key-value block needs one `Row` per data row | ambiguity | junior-developer | Evidenced (D24 vs API vs D7) | `spec-level` |
| C9 | D21's inference exclusion keys on "cells carrying the heading color", but on a theme defining neither path the heading and cell colors are both `Color.NONE` and compare equal — so the exclusion catches all cells or none. The alternative (tag the description) is what D3 explicitly rejected | edge-case | junior-developer | Evidenced (executed) | `spec-level` |
| C10 | Inference is vacuously true when no cells count — a heading-only table or an all-empty column leaves zero counting cells, so "every cell that counts is a number" holds and the column decimal-aligns | edge-case | junior-developer | Evidenced | `spec-level` |
| C11 | D17's "emits nothing to the output stream" — does it bind only a dedicated table routine, or also the general output routine? Measured: `info("")`, `info(Stack())`, `md("")` each emit a newline today, so the two readings give different expected values | ambiguity | test-engineer | Evidenced (executed) | `spec-level` |
| C12 | `wrap(overflow=…)` hard-codes a one-cell marker (`string.py:1957-1976`). A themed multi-cell marker breaks the width invariant on *every* line: `nowrap("abcdefgh").wrap(5, overflow="...")` returns width 7. Test themes inherit the one-cell default, so tests cannot catch it | edge-case | junior-developer | Evidenced (executed) | `plan-level` |
| C13 | Clipping across a double-width character returns a **short** line: `nowrap("漢漢漢漢").wrap(4, overflow="…")` gives width 3. The repo's established property-test shape asserts `≤ width` and passes on it; the spec's invariant is an equality | edge-case | junior-developer | Evidenced (executed) | `plan-level` |
| C14 | Table output must be marked no-wrap or the output routine strips trailing padding and background color: a 10-cell-wide three-line block returns 7/9/1 through `io.info`; the same block in a no-wrap region survives intact | edge-case | junior-developer, software-architect | Evidenced (executed) | `plan-level` |
| C15 | `ctx.str()` never raises — `string.py:2771` catches everything and returns a red error string. A no-raise test written the obvious way is assertion-free and passes with the implementation broken | edge-case | test-engineer, software-architect | Evidenced (executed) | `plan-level` |
| C16 | An independent junction oracle is buildable from `unicodedata` in ~45 lines, stdlib only: 126/162 entries match exactly, 36 are legitimate substitutions, 0 failures. Restoring the historical defect makes it fail | test-strategy | test-engineer | Evidenced (executed) | `plan-level` |
| C17 | The heavy family is a bijection (81 combinations → 81 distinct characters, derivable from Unicode names); the double family maps 81 combinations onto 46 characters, so 35 entries are unreviewed hand-authored approximations. Fidelity to declared weights does not hold in the double family | edge-case | junior-developer | Evidenced (executed) | `plan-level` |
| C18 | Normalize every column to a `(min, max)` pair before allocation and make the allocator pure arithmetic. This structurally eliminates T1's vacuous-exit hole rather than testing for it, and makes the central invariant verifiable without rendering | architecture | software-architect | Evidenced | `plan-level` |
| C19 | Public constructs in `string.py`, layout engine in a private `yuio/_table.py` with a deferred import — byte-for-byte the existing `Md` → `yuio.doc` arrangement. `_table.py` is not scanned by the exports test | architecture | software-architect | Evidenced | `plan-level` |
| C20 | The theme surface is a weight enum, a junction encoder, an accessor, and two scalar defaults — not a restored managed-attribute dict. D6 explicitly rejects per-junction overrides, so the managed machinery would support a capability the spec rejects | architecture | software-architect, junior-developer | Evidenced | `plan-level` |
| C21 | The accessor must return a one-cell default, not `""`. The `get_msg_decoration` precedent returns `""` on a miss and `test_theme.py:352` asserts it; 350 of 512 representable flag combinations are absent from the tables, so a zero-width return silently breaks the invariant | edge-case | test-engineer | Evidenced (executed) | `plan-level` |
| C22 | No new abstraction is needed at the width seam. `ctx.str(value, width=…)` plus `wrap(w, break_long_words=False, overflow=…)` plus a private pad already produce every behavior T4 and D28 require, verified case by case | architecture | software-architect | Evidenced (executed) | `plan-level` |
| C23 | Do not introduce golden files for this module. No `test_string` golden dir exists; the serialiser collides `[]` with `[""]`, which is exactly D17's case; and a golden blesses the implementation's own faults — the same argument T2 makes for junctions | test-strategy | test-engineer, junior-developer | Evidenced | `plan-level` |
| C24 | `Table(["ab", "cd"])` type-checks and is ambiguous, because `str` satisfies `Colorable` and therefore `Sequence[Colorable]`. No checker flags it; D30 forbids raising, so the implementation must choose a meaning | edge-case | junior-developer | Evidenced | `plan-level` |
| C25 | `None` cannot mean both "inherit from theme" and "explicitly absent". Every optional in the package spells inherit as `None`; the table needs a third state for rulers and border | ambiguity | junior-developer | Evidenced (codebase precedent) | `plan-level` |
| C26 | Parallel row descriptions have no sparse addressing. The most-advertised decoration — a divider above a totals row — needs `[Row()] * (len(data) - 1)` filler, and the spec never says whether holes are legal | ambiguity | junior-developer | Anecdotal | `plan-level` |
| C27 | `rows=` does not take rows. `cells` is a sequence of rows; `rows=` is row descriptions. A caller passing data as `rows=` gets an empty table, not an error | ambiguity | junior-developer | Evidenced | `plan-level` |
| C28 | `width=` is construction-time in the committed API, matching `Wrap` and `Hr`, but D15 still says "for one render". F17/F36 made this correction for the border and did not carry it to width | ambiguity | junior-developer | Evidenced | `plan-level` |

### Spec-maturity gate — **TRIPPED on both conditions**

- **Condition 1 — `T#`-contradictions:** threshold is ≥ 2 raised by ≥ 2 distinct specialists. **Actual: 3 contradictions (C1, C2, C3) from 2 distinct specialists.** Met.
- **Condition 2 — `spec-level` findings:** threshold is ≥ 5 raised by ≥ 3 distinct specialists. **Actual: 7 findings (C5–C11) from 3 distinct specialists.** Met.

Both conditions independently satisfied. Note the mitigating context: C2 and C3 converge on the same fix (C4), and every contradiction arrives with a concrete alternative rather than an objection.

### Open questions

| ID | Question | From | Maturity |
|---|---|---|---|
| OQ-1 | Is T1's narrowest-form definition corrected to the tokenizer-computed form, accepting that space-free and wide-script content floors a column at full width? | C1 | `T#-contradiction` |
| OQ-2 | Is T4's "unconstrained natural width" replaced by "measured at the parent's content budget"? | C2, C3, C4 | `T#-contradiction` |
| OQ-3 | What is the default column alignment? | C5 | `spec-level` |
| OQ-4 | Is a row ruler chrome, and does D23's ladder start at row rulers or column rulers? | C6 | `spec-level` |
| OQ-5 | Does alignment apply per line of a cell, or to the cell block as a whole? | C7 | `spec-level` |
| OQ-6 | Is there a table-level ruler default, as D24's rationale implies? | C8 | `spec-level` |
| OQ-7 | How is "carries the heading color" determined when the heading and cell colors are not distinct? | C9 | `spec-level` |
| OQ-8 | What does inference decide when no cells count? | C10 | `spec-level` |
| OQ-9 | Does D17's "emits nothing" bind the general output routine too? | C11 | `spec-level` |
| OQ-10 | Who owns clipping — a table-side primitive that measures the marker, or a fix to the shared wrapper? | C12, C13 | `plan-level` |
| OQ-11 | How is "absent" spelled versus "inherit from theme"? | C25 | `plan-level` |
| OQ-12 | Do row and column description sequences accept holes, a mapping, or must they be full length? | C26 | `plan-level` |
| OQ-13 | Is a bare-string row one cell or N character cells? | C24 | `plan-level` |

### Next-step recommendation

**Pause and sharpen the spec.** Computed deterministically: the spec-maturity gate tripped, which takes precedence over the handoff and unresolved-question rules.

**Resolution source:** none in-round — all thirteen open questions were deferred to R2, and R1 committed nothing. Their eventual resolution sources are recorded on R2 below.

**Decisions produced:** — (R1 committed no decisions; its deterministic recommendation was to pause. Its claim ledger is nevertheless the evidence base for the whole implementation decision log: every full decision D-1 through D-16 cites R1 under `Driven by rounds:`.)

**Changed in plan:** — (no implementation plan existed at R1; [../feature-implementation-plan.md](../feature-implementation-plan.md) was created during R2.)

---

## R2 — Maintainer answers, correction pass, and synthesis

**Specialists engaged:** `project-manager` only. The three round-one specialists were deliberately **not** re-launched. Every one of R1's contradictions arrived with a concrete alternative rather than an objection, and each of the thirteen open questions was answerable by the maintainer, by a correction to a committed artifact, or by re-reading evidence R1 had already produced by execution. Re-launching would have re-derived what R1 established.

**New input provided:**

1. **The maintainer's five answers.** (a) Continue in this skill rather than pause at the spec stage. (b) **Default column alignment is left** — the schedule decision: everything below the alignment layer ships independently, and inferred and decimal alignment become additive enum members once the number predicate exists. (c) **Wide-script and space-free content clipping is accepted**, with the maintainer's framing that the table picks a break policy and the wrapper's lack of a wide-script break rule is the wrapper's concern, not the table's. (d) **The degradation ladder starts at column rulers**; row rulers are never shed, because a horizontal line consumes no width. (e) **D17 binds the table's own rendering only** — an empty table renders to an empty string, and passing it to a general output routine does whatever that routine already does.
2. **A correction pass over the committed artifacts**, applied before this plan was written: [T1](feature-technical-notes.md#t1-column-width-selection) struck its false wide-script justification and now states what the rule actually produces, scoping the wrapper limitation out via [D34](decision-log.md#d34-wide-script-wrapping-is-a-wrapper-concern-not-a-table-concern); [T4](feature-technical-notes.md#t4-width-sensitive-content-must-be-given-its-width) replaced "natural width when unconstrained" with two bounded probes and recorded that measuring at a sentinel is unsafe ([D35](decision-log.md#d35-width-sensitive-content-is-probed-at-two-bounded-widths)); [D24](decision-log.md#d24-the-default-appearance-is-a-full-grid) struck the sentence review disproved; [D15](decision-log.md#d15-width-comes-from-the-render-context-with-a-construction-time-override) was retitled to construction-time; [D5](decision-log.md#d5-alignment-choices-and-what-inference-means) names left as the default; and the specification gained the corrected ladder, the named default, the D17 binding, and a new edge-case row for content with no interior break point.
3. **Three new specification decisions:** [D34](decision-log.md#d34-wide-script-wrapping-is-a-wrapper-concern-not-a-table-concern), [D35](decision-log.md#d35-width-sensitive-content-is-probed-at-two-bounded-widths), [D36](decision-log.md#d36-the-degradation-ladder-starts-at-column-rulers).

### Claim ledger

Raised by the `project-manager` during facilitation and synthesis, not by re-launched specialists. R1's ledger C1–C28 stands unchanged; these continue the counter.

| # | Claim | Category | Specialists | State | Spec-maturity |
|---|---|---|---|---|---|
| C29 | The committed public API shape exists in no artifact. It was pinned with the maintainer during the spec interview and passed to specialists verbally, so C8, C24, C27 and C28 each cite evidence a reader cannot open | process-gap | project-manager | Evidenced (absence confirmed across the specification and all three companions) | `plan-level` |
| C30 | [D23](decision-log.md#d23-below-the-structural-minimum-chrome-is-shed-in-a-stated-order)'s outcome still reads "sheds row rulers, then column rulers, then the border, then padding". [D36](decision-log.md#d36-the-degradation-ladder-starts-at-column-rulers) removed the first rung and the spec's edge-case table was updated; the D23 record was not, so an implementer reading D23 alone builds the wrong ladder | inconsistency | project-manager | Evidenced (decision-log.md D23 vs D36) | `spec-level` (documentation) |
| C31 | D5, D24, D34, D35 and D36 cite findings F48–F52; [team-findings.md](team-findings.md) records F1–F47. The cited decisions all resolve; the finding IDs dangle | inconsistency | project-manager | Evidenced | `spec-level` (documentation) |
| C32 | The spec Summary counts 33 decisions, "32 recorded" findings and 6 open items, against 36 decisions, citations through F52, and Open item 1 discharged by `18cb1eb` | inconsistency | project-manager | Evidenced | `spec-level` (documentation) |
| C33 | C7 is unobservable under left alignment: padding each line of a cell to the column width and padding the cell block's bounding box give the same result, because every line of a block starts at column zero. It therefore constrains the alignment layer only, and not the first slice | resolution | project-manager | Evidenced (derivation from C7 plus the maintainer's left default) | `plan-level` |
| C34 | Spec Open item 3 does not block the shipping path. With no table color path defined, `headers=` still prepends a row whose ruler distinguishes it, so every documented flow renders; the only rule that breaks is [D21](decision-log.md#d21-inference-ignores-heading-colored-and-empty-cells)'s heading exclusion, which lives inside the deferred inferred alignment | resolution | project-manager | Evidenced (D3, D21, D24 read together with C9) | `plan-level` |
| C35 | [T4](feature-technical-notes.md#t4-width-sensitive-content-must-be-given-its-width)'s characterisation of the two-probe result reads inverted — *rigid* content is what yields the same value twice, while fully elastic content returns each probe width and so yields a different pair. The load-bearing rule, two bounded probes and never a sentinel, is unaffected | inconsistency | project-manager | Evidenced (T4 text vs the C2/C3 measurements it was written from) | `plan-level` |

### Open Questions raised

| ID | Question | From | Became |
|---|---|---|---|
| OQ-14 | Does the no-wrap marking survive every intermediate construct a table can be nested inside — `Stack`, `Indent`, `Wrap`, another `Table` — on the way to the output stream? | C14, [D-14](implementation-decision-log.md#d-14-the-rendered-table-is-emitted-as-a-no-wrap-block) | Plan Open Item OI-4; assumption A5 |

### Spec-maturity tags

The gate was **not re-evaluated**; the maintainer overrode R1's pause recommendation explicitly, and that override is recorded as dissent on [D-15](implementation-decision-log.md#d-15-the-integer-layers-ship-and-are-verified-first). What changed underneath it is worth recording, because it is why continuing is defensible rather than merely instructed:

- **All three `T#`-contradictions are discharged.** C1 and C3 by the T1 correction plus [D34](decision-log.md#d34-wide-script-wrapping-is-a-wrapper-concern-not-a-table-concern); C2 and C3 by the T4 correction plus [D35](decision-log.md#d35-width-sensitive-content-is-probed-at-two-bounded-widths). Condition 1 no longer holds.
- **Four of the seven `spec-level` findings are settled** by maintainer answers: C5 (left default), C6 (D36), C8 (no table-level ruler default; D24's claim struck), C11 (D17 binds the table only).
- **The three that remain — C7, C9, C10 — all sit above the alignment layer**, which [D-16](implementation-decision-log.md#d-16-the-alignment-layer-ships-after-the-public-surface) schedules after the first ship. Condition 2's residue does not touch WU1–WU8.
- **Four new `spec-level` documentation inconsistencies** were raised this round (C30, C31, C32) and carried as plan Issues I1 and I2 rather than blocking, because every cited *decision* resolves; only counts and finding IDs have drifted.

### Resolution source

| Open Question | Resolution source | Outcome |
|---|---|---|
| OQ-1 | user input + correction pass | T1 corrected; [D34](decision-log.md#d34-wide-script-wrapping-is-a-wrapper-concern-not-a-table-concern) |
| OQ-2 | user input + correction pass | T4 corrected; [D35](decision-log.md#d35-width-sensitive-content-is-probed-at-two-bounded-widths) |
| OQ-3 | user input | Left; drives [D-15](implementation-decision-log.md#d-15-the-integer-layers-ship-and-are-verified-first), [D-16](implementation-decision-log.md#d-16-the-alignment-layer-ships-after-the-public-surface) |
| OQ-4 | user input | [D36](decision-log.md#d36-the-degradation-ladder-starts-at-column-rulers); ladder starts at column rulers |
| OQ-5 | PM synthesis (Step 8 evidence) | Unobservable under left alignment (C33); deferred to the alignment layer as plan Open Item OI-5 |
| OQ-6 | PM synthesis (Step 8 evidence) + YAGNI gate | No table-level ruler default; deferred with a reopen trigger |
| OQ-7 | deferred | Spec Open item 3 / Dep1; blocks the heading exclusion inside deferred inferred alignment only (C34) |
| OQ-8 | deferred | Spec Open item 4 / Dep2; blocks `Align.INFERRED` and `Align.DECIMAL`, both deferred |
| OQ-9 | user input | [D-17](implementation-decision-log.md#trivial-decisions) |
| OQ-10 | PM synthesis (Step 8 evidence) + YAGNI simpler-version gate | [D-6](implementation-decision-log.md#d-6-clipping-is-a-table-owned-primitive) — table-side primitive; wrapper unchanged |
| OQ-11 | PM synthesis (Step 8 evidence) | [D-4](implementation-decision-log.md#d-4-absent-is-a-weight-not-a-sentinel) — absent is a weight; `None` stays inherit |
| OQ-12 | junior-developer reframing | [D-5](implementation-decision-log.md#d-5-description-sequences-are-positional-sparse-by-none-and-may-be-short) — positional, `None`-sparse, may be short |
| OQ-13 | PM synthesis (Step 8 evidence) | [D-3](implementation-decision-log.md#d-3-a-bare-string-supplied-where-a-row-is-expected-is-one-cell) — one cell |
| OQ-14 | deferred to implementation | Plan Open Item OI-4; verified by execution at WU8 |

### YAGNI gate

Run over every item the two rounds proposed. **Fourteen items deferred**, each with a reopen trigger, recorded in the plan's Deferred (YAGNI) section: a table-level ruler default; review of the 35 double-family junction approximations; a restored managed-attribute theme dict; `ReprContext.get_table_symbol`; a `Border` value object; `Align.INFERRED` and `Align.DECIMAL`; a `weights=` allocator parameter in any form; public clip and pad methods on `ColorizedString`; fixing clipping in the shared wrapper; a golden-file directory for `test_string`; a public `yuio/table.py`; splitting the renderer into layout and drawing objects; a protocol for content to report its own structural minimum; performance testing; and self-referential cell guards.

**One simpler-version substitution** was made: clipping ownership. The larger version — altering the shared wrapper, whose ellipsis path hard-codes a one-cell marker and which every other construct depends on — is recorded as the rejected alternative on [D-6](implementation-decision-log.md#d-6-clipping-is-a-table-owned-primitive).

**Five items survived the gate on evidence**, all of them keeps rather than additions: the independent junction oracle ([D-10](implementation-decision-log.md#d-10-junctions-are-checked-against-an-independent-unicode-oracle)); `(min, max)` normalisation with a pure-arithmetic allocator ([D-7](implementation-decision-log.md#d-7-columns-are-normalised-to-a-min-max-pair-and-the-allocator-is-pure-arithmetic)); a private `yuio/_table.py` behind a deferred import ([D-8](implementation-decision-log.md#d-8-the-layout-engine-lives-in-a-private-module-behind-a-deferred-import)); the minimal theme surface with a one-cell accessor default ([D-9](implementation-decision-log.md#d-9-the-theme-surface-is-minimal-and-the-junction-accessor-is-private)); and the equality-shaped width property test ([D-12](implementation-decision-log.md#d-12-the-width-property-test-asserts-equality-not-an-upper-bound)).

**Decisions produced:** D-1, D-2, D-3, D-4, D-5, D-6, D-7, D-8, D-9, D-10, D-11, D-12, D-13, D-14, D-15, D-16 (full) and D-17, D-18, D-19 (trivial) — all 19, all added this round. See [implementation-decision-log.md](implementation-decision-log.md).

**Changed in plan:** all sections of [../feature-implementation-plan.md](../feature-implementation-plan.md), which was created this round — Source Specification, Outcome, Context, Team Composition and Participation, Implementation Approach (Architecture and Integration Points, Data Model and Persistence, Runtime Behavior, External Interfaces), Decomposition and Sequencing, RAID Log, Testing Strategy, Definition of Done, Specialist Handoffs for Implementation, Deferred (YAGNI), Open Items, Summary. Security Posture, Operational Readiness and On-Call Resilience Posture were deliberately omitted: this is in-process rendering in a library with one runtime dependency, with no deployment, infrastructure, telemetry, auth, PII, outbound call or retry surface.

**Project-manager next-step recommendation:** **Go to synthesis — done.** The plan is written and committable. Execute WU1–WU8 as the first slice; WU9 is gated on OI-5, and the inferred and decimal alignments on Dep2. No open item blocks WU1–WU8.
