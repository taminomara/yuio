# Team Findings: yuio Agent Skill

Behavioral outcomes live in [../feature-specification.md](../feature-specification.md); decisions the findings affected live in [decision-log.md](decision-log.md); load-bearing mechanics live in [feature-technical-notes.md](feature-technical-notes.md).

Reviewers: `han-core:junior-developer` (JD-*), `han-core:user-experience-designer` (UX-*). The two reviews converged on the same core issues; convergent findings are merged into a single F# below and cite both.

## Major findings

### F1: Activation is domain-scoped, not yuio-scoped; false-negative activation unhandled

- **Agent:** junior-developer (JD-001, JD-008), user-experience-designer (UX-01)
- **Finding:** The trigger fires on a task *domain* ("build a CLI / config / parser / …") that many Python libraries share, not on yuio specifically; the only high-precision arm is "code already imports yuio." The spec covers the true-negative (task isn't about yuio) but not the false-negative (task *is* about yuio but the skill never fires), and the Coordinations table omits the host framework that gates activation and its ordering requirement (skill must load before the agent commits to an approach).
- **Resolution:** Require a yuio-specific activation signal (yuio named in the request, or present in the project's dependencies/imports); make the domain list a sub-classification *within* an already-yuio task; state the negative test explicitly; add a false-negative edge-case row; add a host-activation coordination row with its ordering requirement. Introduce D10.
- **Resolved by:** evidence
- **Affected decisions:** D10 (new)
- **Affected tech-notes:** —
- **Changed in spec:** Actors and Triggers, Primary Flow, Edge Cases and Failure Modes, Coordinations

### F2: Version mismatch is the common case, not an edge; Outcome over-promises

- **Agent:** junior-developer (JD-002), user-experience-designer (UX-04)
- **Finding:** The Outcome promises code that "runs against the current library," but D2 targets the *unreleased* 3.0 line while essentially every real project has released 2.5 installed. Several taught capabilities (revised subprocess result, log-pane task, file-include configs, cross-field validation, automatic task nesting) don't exist in 2.5. So "installed differs from target" is the default state, mis-filed as an edge case with a passive mitigation.
- **Resolution:** Dissolved by the "assume in sync" decision (D8): version-mismatch handling is scoped out rather than designed in. The Outcome no longer promises code that "runs against the current library" as a claim needing runtime reconciliation, the version-mismatch edge-case row was removed, and the risk is recorded as a reopenable deferral.
- **Resolved by:** user input
- **Affected decisions:** D2, D8
- **Affected tech-notes:** —
- **Changed in spec:** Outcome, Edge Cases and Failure Modes, Out of Scope, Deferred (YAGNI)

### F3: Source-verification is assumed but never operative; selective pointers miscalibrate trust

- **Agent:** junior-developer (JD-003), user-experience-designer (UX-03)
- **Finding:** The self-correcting story ("facts cite source, source wins on disagreement") only works if the agent actually checks — but the flow has the agent *write code trusting the skill* and only says facts "can be confirmed" by "the agent or a reviewer." There is no forcing function, and a reviewer may not be in the loop for an auto-applied edit. Worse, pointers are selective (only author-tagged "load-bearing" facts), so an un-pointed fact reads as *more* settled — trust rises exactly where drift is unflagged.
- **Resolution:** Dissolved by D8 (assume in sync): the emit-time verification forcing function is not added now. D4 is reframed from "verify against source on disagreement" to "the skill tracks the current docs; consult them for anything uncovered." Emit-time verification is recorded as a reopenable deferral for when the skill can drift.
- **Resolved by:** user input
- **Affected decisions:** D4, D8
- **Affected tech-notes:** —
- **Changed in spec:** Primary Flow, Coordinations, Out of Scope, Deferred (YAGNI)

### F4: The uncovered-API boundary is invisible to the agent, so the fallback never fires

- **Agent:** user-experience-designer (UX-02, "Blocks task"), junior-developer (JD-004)
- **Finding:** The uncovered-case entry conditions are written omnisciently ("the task needs a capability the skill does not describe"). The agent has a compact core that *feels* complete and no self-check that says "this symbol is outside coverage — stop and defer." So the default behavior in an uncovered case is indistinguishable from full coverage, and the agent fills the gap from stale memory — the single most valuable behavior ("defer, don't invent") is unreachable because the agent can't perceive it left covered ground.
- **Resolution:** Make coverage *legible* — commit the core to a positive, enumerable map of what IS covered (the module-ownership map), plus the rule "a yuio symbol/capability not in this map is uncovered → verify against installed source before emitting; do not infer." Turns the entry condition into an agent-checkable one. Ties to D4.
- **Resolved by:** evidence
- **Affected decisions:** D4
- **Affected tech-notes:** —
- **Changed in spec:** Primary Flow, Alternate Flows and States

### F5: No guard against the skill teaching a confident-but-wrong authored fact

- **Agent:** junior-developer (JD-004)
- **Finding:** The failure model only handles facts that *drift* or are *absent* — it assumes the skill's present, non-drifted facts are correct. The research foundation is documented evidence against that: its own prior draft shipped hard falsifications (reversed `Option` args, a fabricated SQL highlighter, off-by-one verbosity, a non-existent `default_factory`). A wrong fact with an authoritative-looking pointer is *more* dangerous than no fact. This is a documented-incident class of risk.
- **Resolution:** Handled at build time, not runtime: the definition of done (D9) is a gap analysis of the skill against yuio's current docs, which compares every claim to the docs and so catches confidently-wrong authored facts — the same class the plan's own adversarial pass caught (419 claims checked, 6 corrected). No runtime content-correctness gate is added (under D8, no emit-time verification machinery is designed now).
- **Resolved by:** user input
- **Affected decisions:** D9
- **Affected tech-notes:** —
- **Changed in spec:** Outcome, Summary

### F6: Success is claimed "observable" but no baseline, measurement, or done-criterion exists

- **Agent:** junior-developer (JD-005), user-experience-designer (Q7)
- **Finding:** The Outcome says success is "observable as fewer wrong-module imports, fabricated symbols, …" — but "fewer" than what? No baseline, no measurement method, and no definition of "done" for the deliverable (all 53 scopes? core under a size? passes an eval?). An implementer cannot tell when they are finished or whether it worked.
- **Resolution:** Definition of done is a gap analysis of the skill against yuio's current documentation (D9) — done when it surfaces no material gaps. The Outcome was reworded to reference this rather than an unmeasured "fewer errors" metric; a standing evaluation harness is deferred under YAGNI (no baseline data exists).
- **Resolved by:** user input
- **Affected decisions:** D9
- **Affected tech-notes:** —
- **Changed in spec:** Outcome, Summary, Deferred (YAGNI)

### F7: No criterion for what belongs in the always-on core; the core front-loads the whole trap catalog

- **Agent:** junior-developer (JD-007), user-experience-designer (UX-07, YAGNI candidate)
- **Finding:** The core's contents are described by adjectives ("compact," "most often mistaken," "easy to get wrong") with no selection rule, and Primary Flow step 2 front-loads "the cross-cutting traps" — but the trap catalog is ~20 items, most tagged to a specific topic, so they can ride with their topic on demand. Front-loading them pads the first-load context and dilutes the routing scent the core should foreground.
- **Resolution:** State the core-membership rule — a fact belongs in the core only if it applies across multiple topics, or if getting it wrong silently produces code that imports/runs but is incorrect. Keep in the core only the routing guide, the module-ownership/coverage map, and the genuinely cross-cutting traps (incl. the version/verify rule); load topic-specific traps with their topic. Introduce D11.
- **Resolved by:** evidence
- **Affected decisions:** D11 (new)
- **Affected tech-notes:** —
- **Changed in spec:** Primary Flow

### F8: Routing is described 1:1 but the real surface is many-to-many; single-task ambiguity has no resolution

- **Agent:** user-experience-designer (UX-05)
- **Finding:** Primary Flow presents routing as a unique task→topic map ("the right topic"). The real routing table is many-to-many (most rows carry "Primary + Also load", distinct tasks converge on shared topics). On an ambiguous subtask the agent picks one plausible topic, gets an adjacent-but-incomplete answer, and — per F4 — has no signal it took the wrong branch.
- **Resolution:** Drop the singular "the right topic"; describe routing as producing a set (primary + co-load); add a disambiguation rule (load the primary named for the concept plus its co-load set; if still unresolved, defer to source per F4).
- **Resolved by:** evidence
- **Affected decisions:** —
- **Affected tech-notes:** —
- **Changed in spec:** Primary Flow, Alternate Flows and States

### F9: The "defer to source" fallback assumes source is on disk, which the greenfield trigger arm doesn't guarantee

- **Agent:** user-experience-designer (UX-06)
- **Finding:** Every fallback resolves to "read yuio's own source." That holds for the maintenance arm (yuio installed) but not the greenfield arm ("asked to build a yuio-based CLI") where yuio may not be installed — precisely where the agent has least context and highest confabulation risk, the safety net is unactionable.
- **Resolution:** Condition the fallback on source availability and state the alternate when absent (obtain yuio to get authoritative source before emitting load-bearing greenfield code, or flag the uncertainty to the developer).
- **Resolved by:** evidence
- **Affected decisions:** D4
- **Affected tech-notes:** —
- **Changed in spec:** Alternate Flows and States, Edge Cases and Failure Modes

### F10: Named-but-empty maintainer actor and an aspirational "fold in later" step

- **Agent:** junior-developer (JD-006, YAGNI candidate)
- **Finding:** A "skill maintainer" actor is named with a responsibility ("keeps the knowledge current"), but the behavior discharging it is entirely deferred (OI-2 open, regeneration pipeline deferred). "The gap becomes a candidate to fold in later" implies a capture behavior no step defines. Both read as commitments the spec doesn't make.
- **Resolution:** Under D8 (assume in sync), the maintainer/currency concern is scoped out: the "skill maintainer" actor was removed, the "fold in later" reduced to a note, and currency folded into the drift deferral. OI-2 (currency) was retired into that deferral.
- **Resolved by:** user input
- **Affected decisions:** D8
- **Affected tech-notes:** —
- **Changed in spec:** Actors and Triggers, Alternate Flows and States, Open Items, Deferred (YAGNI)

### F11: Sequential "pull as you reach it" gives no co-residence guarantee where topics interlock

- **Agent:** user-experience-designer (UX-08, Friction)
- **Finding:** The multi-topic flow optimizes each step for minimal context but says nothing about integration points where two topics' facts must be simultaneously present (e.g., wiring a config into an app after the config facts were pulled — and possibly aged out — at the start). The Exit's boast that context holds "only the topics the task used" removes any co-residence guarantee at the stitch point.
- **Resolution:** Note in the flow that when two topics must interlock, their facts should be co-resident at the integration step (co-load, or re-affirm the earlier topic at the stitch point).
- **Resolved by:** evidence
- **Affected decisions:** —
- **Affected tech-notes:** —
- **Changed in spec:** Alternate Flows and States

## Minor edits

- F12: The "Task spans multiple topics" and "Correcting existing wrong usage" alternate flows restated primary-flow behavior; restructured (spans-multiple-topics enriched per F8/F11; correction folded to a note tied to the coverage map per F4) — junior-developer (JD-009) — Alternate Flows and States.
- F13: OI-2 (currency) was retired — under D8 (assume in sync) currency handling is deferred rather than tracked as an open item — junior-developer (JD-010) — Open Items, Deferred (YAGNI).
