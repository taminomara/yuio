# Feature Specification: yuio Agent Skill

A skill that equips an AI coding agent with accurate, current knowledge of the yuio library so it writes correct, idiomatic yuio code instead of hallucinating APIs.

## Outcome

When an agent works on a task involving yuio, it produces code that matches yuio's current API ([D2](artifacts/decision-log.md#d2-target-the-current-api)): correct symbol names and module locations, correct signatures, the library's idioms followed, and its known traps avoided. An agent that would otherwise guess from stale or invented knowledge instead writes code that runs against the current library. The skill's knowledge is assumed to stay in step with yuio ([D8](artifacts/decision-log.md#d8-assume-the-skill-stays-in-sync-with-yuio)), and its completeness and accuracy are established by a gap analysis against yuio's current documentation ([D9](artifacts/decision-log.md#d9-done-via-gap-analysis-against-current-docs)).

## Actors and Triggers

- **Actors**
  - **AI coding agent** (primary) — the consumer of the skill's knowledge.
  - **Developer** running that agent on a yuio-based project — the indirect beneficiary of the correct output.
- **Triggers** — the skill activates only on a **yuio-specific** signal: yuio is named in the request, or yuio is present in the project (in its declared dependencies or imported by its code). Within an activated yuio task, the *kind* of work — command-line surface, configuration, parsing/validation, terminal output/interaction, task/progress display, subprocess/git integration — selects which knowledge is relevant, but the kind of work alone never activates the skill ([D7](artifacts/decision-log.md#d7-activation-scoped-to-yuio-coding-tasks), [D10](artifacts/decision-log.md#d10-activation-requires-a-yuio-specific-signal)).
- **Negative test** — if a task is a generic command-line/config/parsing task but yuio is neither named nor present in the project, the skill does not activate ([D10](artifacts/decision-log.md#d10-activation-requires-a-yuio-specific-signal)).
- **Preconditions** — the host agent environment exposes the skill, and it becomes available to the agent before the agent commits to an approach or writes code (see Coordinations).

## Primary Flow

1. The agent recognizes a yuio-specific signal and the skill activates ([D10](artifacts/decision-log.md#d10-activation-requires-a-yuio-specific-signal)).
2. The agent immediately receives a compact core: yuio's foundational concepts (its dependency-free philosophy and its type-hint-driven parsing pipeline), a map of which module owns what — which doubles as the map of what the skill covers — a routing guide from the task at hand to the relevant topic(s), and the handful of genuinely cross-cutting traps. Topic-specific detail is deliberately *not* in the core ([D1](artifacts/decision-log.md#d1-single-skill-with-on-demand-topic-knowledge), [D11](artifacts/decision-log.md#d11-core-membership-criterion), [T1](artifacts/feature-technical-notes.md#t1-progressive-disclosure-keeps-agent-context-focused)).
3. For the task, the agent follows the routing guide to a *set* of topics — a primary topic plus the topics that co-load with it — and pulls that set's knowledge, rather than assuming one task maps to exactly one topic; when a subtask's routing is ambiguous, it loads the primary plus co-load set, and if still unresolved treats the area as uncovered (step 5). It pulls only what the task needs, so its working context stays focused on the relevant slice of the API ([D1](artifacts/decision-log.md#d1-single-skill-with-on-demand-topic-knowledge), [T1](artifacts/feature-technical-notes.md#t1-progressive-disclosure-keeps-agent-context-focused)).
4. The agent writes code against the current API — correct symbols, module locations, and signatures — following the library's idioms and steering clear of the catalogued traps. The same knowledge lets it correct existing misuse (wrong module, fabricated symbol, outdated pattern) it encounters while editing ([D2](artifacts/decision-log.md#d2-target-the-current-api), [D3](artifacts/decision-log.md#d3-coverage-from-the-verified-plan)).
5. When the task needs a yuio capability the coverage map does not include, the agent recognizes the area as uncovered and consults yuio's own documentation and source rather than inventing an answer ([D4](artifacts/decision-log.md#d4-tracks-current-docs-consult-them-for-uncovered-cases)).

## Alternate Flows and States

### Task spans several topics that must interlock
- **Entry condition:** the task touches more than one area whose facts must combine (for example, a command-line tool that wires in a configuration and shells out to subprocesses).
- **Sequence:** the agent pulls each area's topic set as it reaches that part of the work ([D1](artifacts/decision-log.md#d1-single-skill-with-on-demand-topic-knowledge)); where two areas must interlock (for example, wiring a configuration into a command at the end), it keeps both areas' facts present at the integration step rather than relying on facts pulled earlier and since crowded out ([T1](artifacts/feature-technical-notes.md#t1-progressive-disclosure-keeps-agent-context-focused)).
- **Exit:** every area is covered, its facts are present when they must combine, and the context holds the topics the task used.

### Capability outside the skill's coverage
- **Entry condition:** the task needs a yuio symbol or capability the coverage map does not list.
- **Sequence:** because the core presents coverage as an enumerable map, the agent can tell it is outside covered ground and consults yuio's own documentation and source as the authority. If the project has yuio available, that source is on hand; on a greenfield task where yuio is not yet present, the agent consults yuio's published documentation, or obtains yuio, before committing load-bearing code ([D4](artifacts/decision-log.md#d4-tracks-current-docs-consult-them-for-uncovered-cases)).
- **Exit:** the agent proceeds from the authoritative source; the gap is a candidate to fold into the skill later.

## Edge Cases and Failure Modes

| Condition | Required Behavior |
|-----------|-------------------|
| The task is a generic command-line/config/parsing task, but yuio is not named or present | The skill does not activate and adds nothing; unrelated work proceeds unaffected ([D10](artifacts/decision-log.md#d10-activation-requires-a-yuio-specific-signal)). |
| The task **is** about yuio, but the activation signal is missed | The agent works unassisted, exactly as it would without the skill — output is unimproved, but there is no silent corruption; reducing this miss rate depends on the host activation surface (see Coordinations). |
| The task needs a capability outside the coverage map | The agent recognizes the uncovered area from the map and consults yuio's documentation/source rather than fabricating ([D4](artifacts/decision-log.md#d4-tracks-current-docs-consult-them-for-uncovered-cases); see alternate flow). |
| A yuio task is greenfield and yuio is not yet installed | The agent's authority for uncovered facts is yuio's published documentation (or an obtained copy), since no local source is available ([D4](artifacts/decision-log.md#d4-tracks-current-docs-consult-them-for-uncovered-cases)). |

## Coordinations

| Coordinating System | Direction | Interaction | Ordering / Consistency Requirement |
|---------------------|-----------|-------------|-----------------------------------|
| yuio's own documentation and source | outbound (authority) | The skill is derived from, and assumed to track, yuio's current documentation and source; the agent consults them directly for anything outside the skill's coverage. | yuio's documentation/source is authoritative for uncovered capabilities; the skill covers the current API and is kept in step with it ([D4](artifacts/decision-log.md#d4-tracks-current-docs-consult-them-for-uncovered-cases), [D8](artifacts/decision-log.md#d8-assume-the-skill-stays-in-sync-with-yuio)). |
| Host agent environment (activation surface) | inbound | The host exposes the skill and decides when it activates for a task. | The skill must be available to the agent before it commits to an approach or writes code; if it is not, activation is a miss (see Edge Cases). |

## Out of Scope

- Teaching general Python or command-line concepts unrelated to yuio.
- Replacing yuio's own user documentation — the skill is agent-facing coding knowledge, not a documentation site.
- Guiding migration between yuio versions (for example 2.x → 3.0) ([D6](artifacts/decision-log.md#d6-no-cross-version-migration-content)).
- Detecting or reconciling divergence between the skill's knowledge and the installed library — the skill is assumed to stay in sync ([D8](artifacts/decision-log.md#d8-assume-the-skill-stays-in-sync-with-yuio)); see Deferred.
- Runtime tooling, linting, or code generation — the skill is knowledge, not machinery.

## Deferred (YAGNI)

### Distribution home for the skill
- **Why deferred:** evidence test — no need to fix the distribution channel now, and the user chose to decide it during implementation; the skill's behavior does not depend on where it ships.
- **Reopen when:** implementation planning begins, or a channel (co-located in the yuio repo vs a standalone package) is chosen.
- **Source:** user input (Skill home = "Decide later").

### Handling skill/code drift and runtime currency
- **Why deferred:** the user directed that the skill be assumed always in sync with the code, so no drift-detection, version-mismatch handling, emit-time source verification, or regeneration machinery is designed now ([D8](artifacts/decision-log.md#d8-assume-the-skill-stays-in-sync-with-yuio)).
- **Reopen when:** the skill can realistically drift from the code — for example, it is distributed independently of yuio or is not refreshed on a yuio release — at which point drift, version mismatch, and emit-time verification become live behaviors (the review findings F2/F3 captured these).
- **Source:** user input; review findings F2, F3, F10, F13 (`team-findings.md`).

### Success-measurement / evaluation harness
- **Why deferred:** simpler-version test — "done" is established by a gap analysis against current docs ([D9](artifacts/decision-log.md#d9-done-via-gap-analysis-against-current-docs)); a standing eval harness would need a confabulation baseline that does not exist yet.
- **Reopen when:** a baseline of agent yuio-error rates is measured and an ongoing regression signal is wanted.
- **Source:** review finding F6 (`team-findings.md`).

### Version-aware teaching (2.5 and 3.0 side by side)
- **Why deferred:** simpler-version test — the user chose to target the current API only; dual-version content roughly doubles maintenance with no current need.
- **Reopen when:** adopters must support a 2.x line and 3.0 simultaneously and the agent must serve both.
- **Source:** user input (API version = "Current main / 3.0").

## Open Items

- **OI-1:** Distribution home — co-located in the yuio repo vs a standalone package.
  - **Resolves when:** implementation planning chooses a channel.
  - **Blocks implementation:** No — the skill's behavior is independent of where it ships.

## Summary

- **Outcome delivered:** an agent produces correct, current, idiomatic yuio code instead of hallucinating APIs.
- **Primary actors:** AI coding agents working on yuio-based code.
- **Decisions settled by evidence:** 5 — see [artifacts/decision-log.md](artifacts/decision-log.md)
- **Decisions settled by user input:** 6 — see [artifacts/decision-log.md](artifacts/decision-log.md)
- **Sub-agents consulted:** junior-developer, user-experience-designer — see [artifacts/team-findings.md](artifacts/team-findings.md)
- **Key adjustments from review:** activation tightened to a yuio-specific signal; coverage made a legible map with an explicit uncovered-→-consult-source fallback; drift/version handling scoped out under an "assumed in sync" decision; "done" defined as a gap analysis against current docs.
- **Remaining open items:** 1
- **Technical notes:** 1 — see [artifacts/feature-technical-notes.md](artifacts/feature-technical-notes.md)
