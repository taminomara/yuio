# Decision Log: yuio Agent Skill

Behavioral statements live in [../feature-specification.md](../feature-specification.md); this file records the history, rationale, evidence, and rejected alternatives for each decision.

## Trivial decisions

### D5: Plan artifacts location

The specification and its artifacts live in `docs/plans/yuio-agent-skill/`. — Referenced in spec: (folder location, not cited inline).

### D6: No cross-version migration content

The skill teaches the current API and does not cover 2.x → 3.0 migration (considered a version-migration section; rejected because the user cut migration framing earlier and adopters are not the skill's audience for upgrade steps). — Referenced in spec: Out of Scope.

### D7: Activation scoped to yuio coding tasks

The skill activates when the agent builds or edits yuio-based code, not for general Python work (considered always-on general availability; rejected because it would cost trigger precision and context for non-yuio tasks). — Referenced in spec: Actors and Triggers.

## Full decisions

### D1: Single skill with on-demand topic knowledge

- **Question:** Should the yuio knowledge be one skill, a family of per-topic skills, or a hybrid?
- **Decision:** One skill that presents a compact core immediately and exposes the deeper per-topic knowledge to be pulled only as a task needs it.
- **Rationale:** yuio knowledge is a single cohesive concern — "write correct yuio code" — whose parts are not independently useful and would not be debugged in isolation, which is the skill-decomposition test for keeping a skill together. Presenting the whole ~53-topic surface at once would crowd the agent's working context; disclosing topics on demand keeps attention on the relevant slice.
- **Evidence:** Skill-building guidance — `skill-decomposition.md` ("one skill, one concern"; split only when parts function independently) and `progressive-disclosure.md` (three-level loading; keep the always-on and on-trigger content lean, push domain knowledge to on-demand material). The topic surface is the verified `SKILLS_PLAN.md` (repo root). User input: chose "One skill + reference files".
- **Rejected alternatives:**
  - Family of per-topic skills with a router — rejected because the topics rarely function independently, multiply the maintained surface, and add routing overhead without a reuse benefit.
  - Hybrid (one entry skill plus heavy sub-skills for large areas) — rejected as premature; no evidence any single area needs to be its own skill yet, and on-demand topic knowledge already bounds context cost.
- **Linked technical notes:** T1
- **Driven by findings:** —
- **Dependent decisions:** D3, D11
- **Referenced in spec:** Primary Flow, Alternate Flows and States

### D2: Target the current API

- **Question:** Which yuio version should the skill teach — the current `main` line (unreleased 3.0), the released 2.5, or both?
- **Decision:** Teach the current API line (the `main` / 3.0-track surface the plan was verified against).
- **Rationale:** The plan was researched and adversarially verified against current source, and the user's prior direction was to teach the current API as fact and drop version-migration framing. Teaching a single current line keeps the knowledge and its maintenance minimal.
- **Evidence:** User input (API version = "Current main / 3.0"); prior conversation direction to teach the current API and cut migration content; `SKILLS_PLAN.md` was built and verified against current source. Risk noted (reviews F2/F4): the target line is unreleased; under D8 the skill is assumed to stay in sync with the code, so version-mismatch handling is scoped out rather than designed in (see spec Deferred).
- **Rejected alternatives:**
  - Released 2.5 — rejected because it omits verified current capabilities (cross-field validation, file-include configs, the log-pane task, the revised subprocess result shape, automatic task nesting) the plan already covers.
  - Version-aware (2.5 and 3.0 together) — rejected under the simpler-version test; roughly doubles content and maintenance with no present need.
- **Linked technical notes:** —
- **Driven by findings:** F2
- **Dependent decisions:** D4, D8
- **Referenced in spec:** Outcome, Primary Flow

### D3: Coverage from the verified plan

- **Question:** What should the skill cover, and how much?
- **Decision:** Cover the verified API surface, the cross-cutting traps, the module-location facts, and the pruned real-world idioms captured in the plan — grouped by topic so unused areas cost nothing until needed.
- **Rationale:** The plan's coverage is grounded in real adopter usage plus a full source pass, which is the evidence that these areas are worth teaching. On-demand disclosure means even niche areas (custom widgets, the docs extension) carry near-zero cost when a task does not touch them, so no trimming is required.
- **Evidence:** `SKILLS_PLAN.md` (repo root) — 53 verified scopes, the trap list, the module-location cheat sheet, and the reviewed idiom set; its provenance appendix records the adversarial verification. Codebase trust class: the plan's load-bearing claims cite yuio source directly.
- **Rejected alternatives:**
  - A trimmed "core only" subset — rejected because on-demand disclosure already bounds the cost of breadth, so dropping verified topics would only create avoidable gaps.
- **Linked technical notes:** —
- **Driven by findings:** —
- **Dependent decisions:** —
- **Referenced in spec:** Primary Flow

### D4: Tracks current docs; consult them for uncovered cases

- **Question:** How does the skill relate to yuio's own documentation and source, and what does the agent do for capabilities the skill does not cover?
- **Decision:** The skill is derived from, and assumed to track, yuio's current documentation and source (see D8). It covers the current API; for any capability outside its coverage — which the agent recognizes from the coverage map — the agent consults yuio's own documentation and source directly rather than inventing an answer.
- **Rationale:** Under the in-sync assumption (D8), the skill is not a competing source of truth to reconcile against the library at emit time; it simply tracks the docs. What remains load-bearing is the *finite coverage* boundary — the agent must be able to tell when it is outside the skill's scope and fall back to the authoritative docs/source, so an uncovered capability produces a lookup rather than a fabrication (review F4). On a greenfield task with no local source, the published docs are that authority (review F9).
- **Evidence:** `evidence-rule.md` (codebase/docs are the trusted current-state anchor); the plan's precedence rule ("yuio's own docs take precedence over consuming repos"). Review findings F4 (coverage must be legible), F9 (greenfield source availability). Depends on D8.
- **Rejected alternatives:**
  - Emit-time source verification of every load-bearing fact (review F3's recommendation) — rejected because D8 assumes the skill stays in sync, so per-call verification is not warranted now; recorded as deferred (spec Deferred).
  - Present the skill as self-contained with no fallback — rejected because coverage is finite, so an uncovered capability would be fabricated.
- **Linked technical notes:** —
- **Driven by findings:** F3, F4, F9
- **Dependent decisions:** —
- **Referenced in spec:** Primary Flow, Alternate Flows and States, Edge Cases and Failure Modes, Coordinations

### D8: Assume the skill stays in sync with yuio

- **Question:** Should the plan design for the skill's knowledge drifting from, or mismatching, the installed library?
- **Decision:** No. For now the skill is assumed to always be in sync with yuio's current code and docs; the plan does not design drift detection, version-mismatch handling, emit-time source verification, or regeneration machinery.
- **Rationale:** A deliberate scope simplification. Designing for drift/mismatch (reviews F2/F3) would add a version-reading step, an emit-time verification forcing function, and a currency pipeline — significant behavior — for a risk the user chose to assume away at this stage. Assuming sync collapses the version-mismatch and drift failure modes and keeps the feature focused on delivering correct knowledge.
- **Evidence:** User input ("assume that skill is always in sync with code"). Review findings F2 (version mismatch), F3 (emit-time verification), F10 (currency actor) surfaced the machinery this decision scopes out. Build-time currency is instead established by D9.
- **Rejected alternatives:**
  - Model drift and mismatch with emit-time source verification and a currency pipeline (review F2/F3 recommendation) — rejected now as premature under the user's assumption; recorded as a reopenable deferral in the spec.
- **Linked technical notes:** —
- **Driven by findings:** F2, F3, F10
- **Dependent decisions:** D4, D9
- **Referenced in spec:** Outcome, Out of Scope, Deferred (YAGNI), Coordinations

### D9: Done via gap analysis against current docs

- **Question:** What is the definition of done for the skill, and how is its accuracy and completeness established?
- **Decision:** Done is a gap analysis of the skill's content against yuio's current documentation: the skill is complete and accurate enough when that comparison surfaces no material gaps. This both defines done and is the build-time mechanism that keeps the skill in sync (D8).
- **Rationale:** The Outcome's earlier "observable as fewer errors" framing implied a measurement with no baseline (review F6). A gap analysis against the current docs is concrete, runnable, and directly checks the two things that matter — coverage completeness and fidelity to the current API — without needing a confabulation baseline. It also addresses the risk of confidently-wrong authored facts (review F5) by comparing every claim against the docs.
- **Evidence:** User input ("DOD by running gap analysis vs current docs"). Review findings F5, F6. The comparison target — yuio's current documentation — is the trusted current-state anchor per `evidence-rule.md`.
- **Rejected alternatives:**
  - "All scopes written" as done — rejected because it checks volume, not fidelity or completeness against the current docs.
  - A standing evaluation harness measuring agent error rates — rejected under the simpler-version test; needs a baseline that does not exist (recorded as deferred).
- **Linked technical notes:** —
- **Driven by findings:** F5, F6
- **Dependent decisions:** —
- **Referenced in spec:** Outcome, Deferred (YAGNI)

### D10: Activation requires a yuio-specific signal

- **Question:** What signal activates the skill, so it fires on yuio work and stays quiet otherwise?
- **Decision:** Activation requires a yuio-specific signal — yuio named in the request, or yuio present in the project (declared dependency or imported). The kind of work (command-line surface, configuration, parsing, …) only sub-classifies an already-yuio task; it never activates the skill on its own. The negative test is stated: a generic command-line/config task in a project without yuio does not activate.
- **Rationale:** The draft trigger listed task *domains* many Python libraries share (argparse/click, pydantic/dataclasses, rich), so it encoded "the domain," not "yuio" — a false-positive risk on non-yuio projects and, read too narrowly, a false-negative on a new module in a yuio project (reviews F1). Gating on a yuio-specific signal fixes both directions.
- **Evidence:** Review finding F1 (junior-developer, user-experience-designer). Consistent with the skill-building guidance on trigger precision. Refines D7.
- **Rejected alternatives:**
  - Activate on the task domain alone — rejected because it fires on non-yuio projects doing the same kind of work.
- **Linked technical notes:** —
- **Driven by findings:** F1
- **Dependent decisions:** —
- **Referenced in spec:** Actors and Triggers, Primary Flow, Edge Cases and Failure Modes

### D11: Core-membership criterion

- **Question:** What belongs in the always-present compact core versus the on-demand topic knowledge?
- **Decision:** A fact belongs in the core only if it applies across multiple topics, or if getting it wrong silently produces code that imports and runs but is incorrect. The core therefore holds the routing guide, the module-ownership/coverage map, and the genuinely cross-cutting traps; topic-specific traps and detail load with their topic.
- **Rationale:** The draft described the core by adjectives ("compact," "most often mistaken") with no rule, and front-loaded the whole ~20-item trap catalog — most of it topic-specific — padding the first-load context and diluting the routing signal (reviews F7). A membership rule makes "compact core" falsifiable and keeps the always-on content earning its place.
- **Evidence:** Review finding F7 (junior-developer, user-experience-designer YAGNI candidate). Consistent with `progressive-disclosure.md` (keep on-trigger content lean; push domain knowledge on-demand). Depends on D1.
- **Rejected alternatives:**
  - Keep the full trap catalog and cheat sheet in the core — rejected under the simpler-version test; topic-specific traps ride with their topic on demand.
- **Linked technical notes:** T1
- **Driven by findings:** F7
- **Dependent decisions:** —
- **Referenced in spec:** Primary Flow
