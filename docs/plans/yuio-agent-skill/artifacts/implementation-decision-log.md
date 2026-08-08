# Implementation Decision Log: yuio Agent Skill

<!--
This file records every implementation decision committed while planning the yuio
agent skill. Behavioral and implementation statements live in
[../feature-implementation-plan.md](../feature-implementation-plan.md) — this file
captures the question, rationale, evidence, and rejected alternatives for each
decision. Round-by-round history lives in
[implementation-iteration-history.md](implementation-iteration-history.md).

The spec-stage decision log (D1–D11) and technical note T1 are inherited ground
truth; they are cited here, not re-opened. Implementation decisions use the
hyphenated `D-N` form to keep them distinct from the spec's `DN` decisions.
-->

## Trivial decisions

- D-10: Build workspace is an in-repo working location — the skill is authored in a writable working location (an in-repo workspace) so the build can proceed while the published/distribution home stays deferred (spec [OI-1](../feature-specification.md#open-items)); the working location does not block the build (R1 CL-6). — Referenced in plan: Implementation Approach, Open Items.

## Full decisions

### D-1: Per-cluster synthesize-then-review-fix build workflow

- **Question:** How is each reference cluster produced and quality-gated?
- **Decision:** For each cluster, one agent **synthesizes** the reference from `SKILLS_PLAN.md`'s already-cited facts — touching yuio source only to fill or confirm, not to re-derive — then a **review→fix loop** runs against the critical/warning rubric ([D-3](#d-3-critical-versus-warning-rubric-and-cap-4-severity-split)) until the review surfaces no criticals and no warnings, or a fixed **cap of 4** iterations is reached. At the cap, residual **criticals escalate to a human gate (do not ship)** and residual **warnings ship-with-warnings (recorded)**.
- **Rationale:** Operationalizes the user's per-reference synthesize→review→fix idea into a terminating loop. Because the content source is already source-verified ([D-7](#d-7-lean-on-existing-citations-no-per-reference-re-verification-swarm)), one synthesis pass plus a bounded review is sufficient; the cap terminates the loop without becoming the done-criterion, which stays D9.
- **Evidence:** User-provided execution idea (`.discovery-notes.md` §"User-provided execution idea"); R1 CL-2 (rubric), CL-3 (cap-4 severity split), CL-8 (lean on citations); junior-developer F-B/F-G, test-engineer §1.
- **Rejected alternatives:**
  - Uncapped review loop — rejected because the loop needs a terminating bound; the bound is deliberately not a done-criterion (DoD stays D9 via [D-5](#d-5-definition-of-done-substrate-is-freshly-derived-current-source-docs)).
  - Synthesize once with no review — rejected because it misses the confident-but-wrong class the research foundation documents (SKILLS_PLAN's own 6 falsifications; spec [F5](team-findings.md#f5-no-guard-against-the-skill-teaching-a-confident-but-wrong-authored-fact)).
- **Specialist owner:** test-engineer (rubric and loop), junior-developer (build sequencing).
- **Revisit criterion:** if a cluster repeatedly escalates criticals at the cap (a systemic synthesis-quality problem, not a one-off), or if the rubric proves to misclassify the failure class.
- **Dissent (if any):** —
- **Driven by rounds:** R1
- **Dependent decisions:** —
- **Referenced in plan:** Implementation Approach, Decomposition and Sequencing

### D-2: Reference clusters are the twelve module-aligned Part-1 groups

- **Question:** How do the 53 verified scopes / 6 Parts map to concrete reference files?
- **Decision:** Reference files are the **~12 module-aligned Part-1 headings** of `SKILLS_PLAN.md` (Foundations; CLI building/`app`; Configs/`config`; Parsing & validation/`parse`+`ty`; IO output; IO interaction; Tasks & progress; Logging integration; Themes & colors/`theme`+`color`; Widgets/`widget`; Subprocess & git/`exec`+`git`; Auxiliary), **not one file per scope**. Part 3's "Primary / Also load" relationships are encoded as in-file cross-links.
- **Rationale:** yuio's docs are per-module, so module-aligned clusters mirror the authority surface and keep the co-load graph legible. One-file-per-scope (53 files) is symmetry with no evidence forcing it and multiplies files and cross-links for no reuse benefit.
- **Evidence:** R1 CL-5 (junior-developer F-D, test-engineer OQ-1); `SKILLS_PLAN.md` Part 1 (12 `###` headings, confirmed); docs are per-module (`docs/source/main_api/`, `internals/`, `ext/`).
- **Rejected alternatives:**
  - One file per scope (53 files) — rejected under the simpler-version test; multiplies the maintained surface and the cross-link graph with no reuse benefit (recorded in Deferred (YAGNI)).
- **Specialist owner:** junior-developer.
- **Revisit criterion:** if a single cluster grows large enough that a topic inside it is loaded or debugged independently (the skill-decomposition split test), warranting its own file.
- **Dissent (if any):** —
- **Driven by rounds:** R1
- **Dependent decisions:** D-1, D-4
- **Referenced in plan:** Implementation Approach, Decomposition and Sequencing

### D-3: Critical-versus-warning rubric and cap-4 severity split

- **Question:** What counts as a critical versus a warning in the review→fix loop, and what happens when the cap is reached with items unresolved?
- **Decision:** **Critical** = a claim that contradicts current yuio source (wrong or absent symbol, wrong module attribution, wrong signature / argument order / keyword-only-ness / default, fabricated behavior or value) **or** a T1 placement violation (topic-specific detail placed in the always-on core, or a cross-cutting fact buried in one topic). **Warning** = correct-but-uncited, a missing idiom or trap, unclear phrasing, or a missing co-load link. At **cap 4**: unresolved **critical → escalate to a human gate (does not ship)**; unresolved **warnings → ship-with-warnings (recorded)**.
- **Rationale:** The severity line is drawn at the real failure class — the six falsifications SKILLS_PLAN's own adversarial pass caught — and at the T1 placement contract. A confidently-wrong fact is more dangerous than an omission, so criticals block ship; cosmetic warnings do not. The cap terminates the loop but is explicitly not the done-criterion (that stays D9).
- **Evidence:** R1 CL-2, CL-3 (test-engineer §1, junior-developer F-B); spec [F5](team-findings.md#f5-no-guard-against-the-skill-teaching-a-confident-but-wrong-authored-fact) (documented falsification class); technical note [T1](feature-technical-notes.md#t1-progressive-disclosure-keeps-agent-context-focused) (progressive-disclosure placement contract).
- **Rejected alternatives:**
  - Single severity / any-unresolved-item-blocks — rejected because it over-blocks ship on cosmetic warnings and fails to distinguish the fatal class from the merely imperfect.
  - Treat the cap as the done-criterion — rejected because a bound counts iterations, not fidelity; done stays a D9 gap analysis ([D-5](#d-5-definition-of-done-substrate-is-freshly-derived-current-source-docs)).
- **Specialist owner:** test-engineer.
- **Revisit criterion:** if warnings routinely mask latent criticals, or the escalation gate fires so often that the synthesis approach (not the rubric) is the problem.
- **Dissent (if any):** —
- **Driven by rounds:** R1
- **Dependent decisions:** D-1
- **Referenced in plan:** Implementation Approach, Testing Strategy, Definition of Done

### D-4: The skill core is a separate build step

- **Question:** Is the `SKILL.md` core produced by the per-cluster loop, or on its own?
- **Decision:** The core is a **distinct build step**, sequenced **after** the reference clusters exist. Its inputs are Part 3 (routing), Part 5 (module cheat sheet → coverage map), and **only the cross-cutting subset** of Part 4's traps. Its acceptance is the D11 core-membership rule plus T1's **≤500-line ceiling**.
- **Rationale:** The core is a different artifact — different inputs, different acceptance test — than a topic reference, so it does not fit the per-cluster loop. Sequencing it after references lets the routing guide point at reference files that actually exist.
- **Evidence:** R1 CL-4 (junior-developer F-C); spec [D11](decision-log.md#d11-core-membership-criterion) (core-membership criterion), [T1](feature-technical-notes.md#t1-progressive-disclosure-keeps-agent-context-focused) (≤500-line ceiling); `SKILLS_PLAN.md` Parts 3/4/5.
- **Rejected alternatives:**
  - Build the core first, or fold it into the per-cluster loop — rejected because the routing guide would point at not-yet-existing files and the core would be graded by the wrong (topic-level) rubric rather than D11 + T1.
- **Specialist owner:** junior-developer.
- **Revisit criterion:** if the core exceeds the ≤500-line ceiling while honoring the D11 membership rule, forcing a re-split of what the core carries.
- **Dissent (if any):** —
- **Driven by rounds:** R1
- **Dependent decisions:** —
- **Referenced in plan:** Implementation Approach, Decomposition and Sequencing

### D-5: Definition-of-done substrate is freshly derived current-source docs

- **Question:** What does the D9 gap analysis compare the skill against?
- **Decision:** The D9 comparison target is **freshly derived from current yuio source** — the docstrings surfaced across `main_api` + `internals` + `ext`, not the checked-in built HTML. Content that has no yuio-docs authority (scope 53's PEP 723 header; Part 6 adopter idioms) is validated for **non-contradiction against its actual authority**, not for docs-completeness.
- **Rationale:** `docs/source/main_api/*.rst` are `.. automodule::` stubs, so the real API docs are the source docstrings; ~15 of the 53 scopes teach modules under `internals/` + `ext/`, so the substrate must span all three doc trees; and the checked-in `docs/build/html` is git-ignored and ~3 months stale (index 2026-05-17 vs source 2026-08-01), so it cannot be the anchor. Under D8 ("assume in sync") this fresh-source substrate is the single remaining build precondition.
- **Evidence:** R1 CL-1, CL-7 (junior-developer F-A/F-F, test-engineer §2); `docs/source/main_api/*.rst` are automodule stubs; `docs/source/internals/` and `docs/source/ext/` trees; spec [D8](decision-log.md#d8-assume-the-skill-stays-in-sync-with-yuio), [D9](decision-log.md#d9-done-via-gap-analysis-against-current-docs).
- **Rejected alternatives:**
  - Compare against the checked-in `docs/build/html` — rejected because it is git-ignored and ~3 months stale relative to source.
  - Compare against the `main_api/*.rst` text only — rejected because those files are automodule stubs and omit the internals/ext scopes entirely.
- **Specialist owner:** test-engineer.
- **Revisit criterion:** if yuio's doc layout changes — e.g., `main_api` stops being automodule stubs, or `internals`/`ext` are folded into the main API tree.
- **Dissent (if any):** —
- **Driven by rounds:** R1
- **Dependent decisions:** D-8
- **Referenced in plan:** Definition of Done, Testing Strategy

### D-6: Explicit module coverage map in the core

- **Question:** How does an agent recognize that a symbol is outside the skill's coverage so the D4 fallback fires?
- **Decision:** The core carries an **explicit module / `__all__` enumeration** as its coverage map, so an agent can recognize an off-map symbol and fall back to consulting yuio's own docs/source ([D4](decision-log.md#d4-tracks-current-docs-consult-them-for-uncovered-cases)). This same enumeration is the reference point the completeness probe ([D-8](#d-8-scripts-limited-to-the-one-completeness-probe)) diffs against.
- **Rationale:** D4's uncovered→consult behavior is only reachable if coverage is legible (spec F4); an explicit `__all__` enumeration makes the coverage boundary agent-checkable and gives the completeness probe a concrete surface to diff.
- **Evidence:** R1 CL-12 (test-engineer OQ-2); spec [D4](decision-log.md#d4-tracks-current-docs-consult-them-for-uncovered-cases), [F4](team-findings.md#f4-the-uncovered-api-boundary-is-invisible-to-the-agent-so-the-fallback-never-fires); yuio's public modules expose `__all__` (confirmed: 24 of 26 `.py` files, the two without being non-public).
- **Rejected alternatives:**
  - Describe coverage in prose / by adjectives only — rejected because the boundary stays invisible to the agent and the defer-don't-invent fallback never fires (spec F4).
- **Specialist owner:** test-engineer.
- **Revisit criterion:** if a covered yuio module stops exposing `__all__`, removing the enumeration source.
- **Dissent (if any):** —
- **Driven by rounds:** R1
- **Dependent decisions:** D-4, D-8
- **Referenced in plan:** Implementation Approach, Definition of Done

### D-7: Lean on existing citations; no per-reference re-verification swarm

- **Question:** Should each reference re-run SKILLS_PLAN's provenance verification before it is trusted?
- **Decision:** No. `SKILLS_PLAN.md` is already source-verified with `file:line` citations, so each cluster gets **one synthesis pass plus one D9 gap pass**, touching source only to fill or confirm. The 8-validator provenance swarm is **not** re-run per reference.
- **Rationale:** Re-verifying already-verified content is duplicated effort with no evidence forcing it; the D9 gap pass already catches any surviving critical, so a second full verification swarm buys nothing.
- **Evidence:** R1 CL-8 (junior-developer F-G); `SKILLS_PLAN.md` Appendix (verification provenance — 419 claims checked, 6 corrected).
- **Rejected alternatives:**
  - Re-run the 8-validator verification swarm per reference — rejected under the evidence test; the content is already source-verified and the D9 gap pass is the remaining fidelity check (recorded in Deferred (YAGNI)).
- **Specialist owner:** junior-developer.
- **Revisit criterion:** if the synthesis pass surfaces a critical rate high enough to suggest SKILLS_PLAN's citations have decayed against current source.
- **Dissent (if any):** —
- **Driven by rounds:** R1
- **Dependent decisions:** D-1
- **Referenced in plan:** Implementation Approach, Deferred (YAGNI)

### D-8: Scripts limited to the one completeness probe

- **Question:** What deterministic scripts, if any, does the build warrant?
- **Decision:** Exactly one — a `__all__`-vs-coverage **set-difference completeness probe** (per module), run as a one-shot DoD aid. **Fidelity** (prose vs. docstring) stays an **agent judgment**; no fidelity- or gap-mechanization scripts, and no standing drift machinery.
- **Rationale:** Fidelity is not mechanizable — comparing a prose claim to a docstring is a judgment both specialists agree a script cannot make. The one place a script earns its keep is the completeness diff: a deterministic set operation that the explicit coverage map ([D-6](#d-6-explicit-module-coverage-map-in-the-core)) makes meaningful, catching any module symbol the coverage map fails to route.
- **Evidence:** R1 CL-9 (test-engineer §2 "one script"; junior-developer F-G "default none, add on concrete need" — the probe is that concrete need); [D-6](#d-6-explicit-module-coverage-map-in-the-core) coverage map; yuio's public modules expose `__all__`.
- **Rejected alternatives:**
  - No scripts at all — rejected because the completeness diff is a cheap deterministic set operation that catches un-routed symbols a human reviewer can miss.
  - Scripts to mechanize the fidelity / gap judgment — rejected because fidelity is a prose-vs-docstring agent judgment, not a mechanizable check (recorded in Deferred (YAGNI)).
- **Specialist owner:** test-engineer.
- **Revisit criterion:** if a second deterministic need appears with concrete evidence that a script (not a judgment) is the right tool.
- **Dissent (if any):** test-engineer initially favored a DoD script; junior-developer favored none. Reconciled under disagree-and-commit to exactly one probe (recorded R1 CL-9, Disputed→reconciled).
- **Driven by rounds:** R1
- **Dependent decisions:** —
- **Referenced in plan:** Implementation Approach, Definition of Done, Deferred (YAGNI)

### D-9: Proportionate acceptance checks beyond the definition of done

- **Question:** What acceptance does the skill get beyond the D9 gap analysis?
- **Decision:** A proportionate **manual triggering set** ([D10](decision-log.md#d10-activation-requires-a-yuio-specific-signal): the skill fires on a yuio-specific signal and stays silent on a generic argparse / pydantic / rich task) plus **functional checks** — routing + co-load per Part 3, multi-topic interlock, and the uncovered→consult-docs fallback ([D4](decision-log.md#d4-tracks-current-docs-consult-them-for-uncovered-cases)) — run **3–5×**.
- **Rationale:** The DoD gap analysis checks content fidelity and coverage, but not the behaviors the spec commits to at load time — D10 activation, D1/T1 routing and co-load, D4's defer-don't-invent fallback. Proportionate manual checks exercise those without standing harness machinery.
- **Evidence:** R1 CL-10 (test-engineer §3); spec [D10](decision-log.md#d10-activation-requires-a-yuio-specific-signal), [D4](decision-log.md#d4-tracks-current-docs-consult-them-for-uncovered-cases), [D1](decision-log.md#d1-single-skill-with-on-demand-topic-knowledge), [T1](feature-technical-notes.md#t1-progressive-disclosure-keeps-agent-context-focused).
- **Rejected alternatives:**
  - Standing eval harness / automated trigger-rate statistics / performance-comparison harness / Haiku multi-model triggering matrix — rejected under the evidence test; all require a confabulation baseline that does not exist (spec [F6](team-findings.md#f6-success-is-claimed-observable-but-no-baseline-measurement-or-done-criterion-exists); recorded in Deferred (YAGNI)).
- **Specialist owner:** test-engineer.
- **Revisit criterion:** if a confabulation baseline of agent yuio-error rates is measured (a standing eval then reopens) or the skill is slated for a faster-tier subagent (the triggering matrix reopens).
- **Dissent (if any):** —
- **Driven by rounds:** R1
- **Dependent decisions:** —
- **Referenced in plan:** Testing Strategy, Definition of Done
