# Review Iteration History: Term, theme and policy split

This file records how the review of the change plan at
[../change-plan.md](../change-plan.md) evolved across rounds. Findings raised in each
round live in [review-findings.md](review-findings.md). The plan's own "Review History"
section points here.

## R1: Parallel specialist review of the converged plan

- **Mode:** team
- **Spec-aware mode:** not engaged
- **Specialists engaged:** han-core:junior-developer, han-core:adversarial-validator, han-core:evidence-based-investigator, han-core:concurrency-analyst, han-core:structural-analyst
- **New input provided:** The plan as it stood after the operator's design iterations (1527 lines), the three companion artifacts, and the project context from CLAUDE.md. No prior review files existed.
- **What was checked:** Unit self-sufficiency (each unit's delta list against its prose and file list), the colour precedence table against today's `yuio/term.py`, the `None` width rule against every arithmetic site, the `_IoState` sketches against each other, the concurrency of the adaptation push, `_configure` and `reconfigure` on the free-threaded build, the import graph among `yuio.term`, `yuio.theme`, `yuio.string`, `yuio.io`, `yuio.widget` and `yuio.app`, every count and test name the plan cites, the cherry-pick's applicability, and the YAGNI evidence for each new public name.
- **Questions surfaced to user:** Two resolutions applied under a recommendation and flagged for confirmation: `yuio.io.get_term()` returns after the operator's earlier drop, because `get_stderr()` yields Yuio's wrapper under `App.run` (F2); piped `--help` wraps at 80 rather than going unlimited, following argparse (F22).
- **Findings raised:** F1, F2, F3, F4, F5, F6, F7, F8, F9, F10, F11, F12, F13, F14, F15, F16, F17, F18, F19, F20, F21, F22, F23, F24, F25, F26, F27, F28, F29, F30, F31
- **Changed in plan:** Target State, Surface Delta (S-1, S-5, S-8, S-11, S-12, S-16, S-17, S-23, S-25, S-28, S-33, S-36, S-37, S-41 added), Behavior Changes, Change Units (Units 1 to 5 and 7), Risks, Cut for Scope, Open Items, Review History. Decision log: D-3, D-4, D-6, D-7, D-9, D-10, D-11, D-12, D-17, D-18, D-34, D-36, D-38, D-42. Current-state findings: C-7.
- **Changed in tech-notes:** —
- **Stability assessment:** Structural changes this round: medium. The ownership model held; the round moved work between units, pinned four sketches that disagreed, added one accessor and one private core, and recorded three concurrency residuals. Probability of meaningful improvement next round: above 80%, because the unit re-ordering and the new `_process_term` and `get_term` contracts have not been reviewed.
- **Next-step recommendation:** Continue to R2. Re-engage han-core:junior-developer and han-core:adversarial-validator with the round-1 findings and edits, focused on Units 1, 3 and 4 as re-cut, S-41 and the wrapper caveat, and the two flagged resolutions.

## R2: Specialist re-review of the round-1 edits

- **Mode:** team
- **Spec-aware mode:** not engaged
- **Specialists engaged:** han-core:junior-developer, han-core:adversarial-validator, han-core:evidence-based-investigator, han-core:concurrency-analyst, han-core:structural-analyst
- **New input provided:** The plan as edited in R1, the R1 findings file with every resolution, and a brief per specialist naming what R1 changed: the re-cut units, `_process_term` and `_resolve_color_support`, `yuio.io.get_term()`, the wrapper caveat, the width default flip, the help-at-80 rule, the self-locking push, and the locked prompt-state memo. Each was asked for new findings only and to attack the R1 resolutions.
- **What was checked:** Unit self-sufficiency after the re-cut, including the interim types Unit 3 needs; every sentence R1 could have made stale; the new colour contracts against today's converter; the width flip against the wrappers' own resolution idiom and the bare context constructor; the help rule against both CLI formatter classes; the push's callers and the paths that reach a channel without it; a display built re-entrantly during the push; lock order between the two modules; the doctests; every line number R1 cited.
- **Questions surfaced to user:** none new; the two R1 items (F2, F22) stay flagged.
- **Findings raised:** F32, F33, F34, F35, F36, F37, F38, F39, F40, F41, F42, F43, F44, F45, F46, F47
- **Changed in plan:** Target State, Surface Delta (S-5, S-8, S-11, S-12, S-13, S-14, S-23, S-25, S-32, S-33, S-36, S-37), Risks, Change Units (Units 2 to 6), Review Findings. Decision log: D-4, D-5, D-6, D-7, D-10, D-11, D-17, D-20, D-28, D-31, D-36. Current-state findings: C-7.
- **Changed in tech-notes:** —
- **Stability assessment:** Structural changes this round: medium. The ownership model held again; the round pinned the colour-reading rule precisely, made the push the one writer and the one place the display is re-themed, closed three paths that bypassed the push, and fixed the width flip at the four sites that could not express it. Probability of meaningful improvement next round: above 80%, because the push's new display step and the accessor rule are unreviewed and the width table gained three rows.
- **Next-step recommendation:** Continue to R3, the cap for a large plan, with the same five specialists briefed on the R2 edits.

## R3: Final specialist re-review of the round-2 edits

- **Mode:** team
- **Spec-aware mode:** not engaged
- **Specialists engaged:** han-core:junior-developer, han-core:adversarial-validator, han-core:evidence-based-investigator, han-core:concurrency-analyst, han-core:structural-analyst
- **New input provided:** The plan as edited in R2, the findings file through F47, and a brief per specialist naming the R2 changes: the colour-reading rule, Unit 3's interim overloads, the S-8 split, the width rows, the accessor rule, the push reconfiguring the display, and the removed pre-clear. Each was asked for new findings only and to attack the R2 resolutions.
- **What was checked:** Unit self-sufficiency after R2, stale sentences, the accessor rule against the two pinned sketches that implement it, `_display()`'s order against the re-entrant build, the per-message lock cost, the two CLI formatter classes' interaction, the interim palette stamp in Unit 4, the interim overloads against live call sites, the inner-width row, and every line range R2 cited.
- **Questions surfaced to user:** none new; F2 and F22 stay flagged.
- **Findings raised:** F48, F49, F50, F51, F52, F53, F54, F55, F56, F57, F58, F59, F60
- **Changed in plan:** Target State, Surface Delta (S-11, S-15, S-25), Behavior Changes, Change Units (Units 2 to 5), Risks. Decision log: D-6, D-10, D-11, D-12, D-17, D-36. Findings file: four citations.
- **Changed in tech-notes:** —
- **Stability assessment:** Structural changes this round: low. No ownership or contract changed shape; the round added two accessors the rule already implied, pinned one ordering, split two delta entries across units, and recorded two accepted costs. Probability of meaningful improvement next round: below 80%. The round produced more than two findings and some were major, so the deterministic stop rule is not met; the size cap of three rounds is.
- **Next-step recommendation:** Stop at the cap. Every R3 finding is resolved in the plan. What remains for the operator: confirm the reinstated `yuio.io.get_term()` (F2) and the help-and-usage-hint 80-column rule (F22, F52).

## R4: Operator follow-up on the flagged resolutions

- **Mode:** lightweight
- **Spec-aware mode:** not engaged
- **Specialists engaged:** none; the operator's answers to the review summary, applied by self-review
- **New input provided:** The operator's three answers: the stdio-wrap fix is a crutch and the design is wrong; keep `get_term()`; keep the 80 clamp but make the usage hint handle a missing width.
- **What was checked:** Which module reads and which mutates `sys.stderr`; whether `color_support=None` on a constructor is `allow_env_overrides` again (it is); whether the resolver should be public (no: two in-tree callers, and D-4 names the reopening trigger).
- **Questions surfaced to user:** whether `_resolve_color_support` should be public; answered here as private.
- **Findings raised:** F61, F62, F63
- **Changed in plan:** Target State, Surface Delta (S-5, S-6, S-8, S-11, S-25, S-36, S-37, S-41), Behavior Changes, Change Units (Unit 4), Open Items, Review History. Decision log: D-4, D-6, D-11, D-19, D-20, D-22, D-34, D-36. At the operator's request, Target State gained two diagrams: the data flow between `yuio.term` and `yuio.io`, and the colour decision tree.
- **Changed in tech-notes:** —
- **Stability assessment:** Structural changes this round: medium in one place, the colour ownership, and none elsewhere. Probability of meaningful improvement next round: below 80%.
- **Next-step recommendation:** Stop. The plan is ready for `plan-work-items` unless the operator wants further revisions.
