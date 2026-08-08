# Decision Log: yuio AI Skill Delivery

Behavioral statements live in [../feature-specification.md](../feature-specification.md); this file records the history, rationale, evidence, and rejected alternatives for each decision.

## Trivial decisions

### D7: Delivered as a `python -m`-invocable module under `yuio.ext`

The delivery command is a yuio module run as `python -m yuio.ext.ai …`, built with yuio's own app framework, mirroring the existing `python -m yuio.dbg` pattern and the `python -m vhs` precedent (considered a separately-published console script; rejected because the module form matches the requested layout and keeps yuio "a library, not a CLI tool" while still exposing a runnable command). Implementation-level; the module path stays out of the spec, which refers to "a yuio command." — Referenced in spec: (not cited inline; the "a yuio command" framing appears in Actors and Triggers, User Interactions).

### D8: Reuse the completions package-data reader

resolve reuses the same "read data bundled in the installed package, handling both a real on-disk path and a wheel/zipimport install" logic that the shell-completion generator already uses, factored out into a shared helper (considered writing a second independent reader; rejected because the behavior must match and duplication would drift). Pure implementation — `plan-implementation` owns the extraction and the exact helper. — Referenced in spec: (not cited inline; informs Primary Flow, D3, and T1).

### D9: No `AGENTS.md` emission

install writes only the skill; it does not create an `AGENTS.md` or any repository-level agent-configuration file (considered emitting a thin `AGENTS.md` pointer for broader tool reach; rejected because repository-level agent config is the consuming maintainer's decision, not this command's). — Referenced in spec: Out of Scope.

### D10: Plan artifacts location

The specification and its artifacts live in `docs/plans/yuio-skill-delivery/`. — Referenced in spec: (folder location, not cited inline).

### D11: resolve returns the guidance index

resolve returns the location of a single guidance index (the references root) as its sole machine-readable success output, with failures reported so an automated caller can tell them apart from a path; the installed skill directs the assistant to read that index and then pull topic files on demand, following the guidance's own navigation (considered returning one concatenated guidance file, or decorating the output with human-readable text; rejected because concatenation defeats the progressive-disclosure design owned by the content feature, and decoration makes the output unreliable for an automated caller). — Driven by findings: F2, F7. — Referenced in spec: Primary Flow, Edge Cases and Failure Modes, User Interactions, Coordinations.

### D12: Run with the project interpreter

The installed skill's body instructs the assistant to run resolve with the project's own interpreter (the environment where yuio is installed), so the requirement is conveyed rather than left to guesswork; and the command fails clearly when invoked where yuio is absent, as a backstop (considered assuming a system interpreter, or leaving the interpreter unstated; rejected because the wrong interpreter is a common, silent agent-run failure). — Driven by findings: F4. — Referenced in spec: Actors and Triggers, Primary Flow, Edge Cases and Failure Modes.

## Full decisions

### D1: Resolve-indirection as the delivery mechanism

- **Question:** How should the skill deliver yuio guidance into a project so it always matches the installed yuio version — copy the guidance in, link to it, or something else?
- **Decision:** install writes a small skill whose body carries no guidance; it instructs the assistant to run a resolve operation that returns current guidance drawn live from the installed yuio. The deep content is never copied into the project.
- **Rationale:** The requirement is that the guidance track the installed yuio version. Resolving live gives that by construction — the assistant always reads guidance from the library it actually has, so there is nothing to re-sync and no copied duplicate to age. It also sidesteps the multi-file directory-copy problem (an Agent Skills bundle is a folder of topic files, not one file) and the fragility of symlinking into an installed package.
- **Evidence:** User input (the resolve-indirection design and "resolve-only for v1"). Research report `docs/plans/yuio-agent-skill/research-cross-provider-packaging-and-version-sync.md` — the Agent Skills `SKILL.md` format is the portable content standard, the multi-file copy path is real new work, and reading from the installed package gives zero drift. Web trust class for the research's external sources; the codebase reader that makes live resolution feasible is in `yuio/complete.py` (see D8).
- **Rejected alternatives:**
  - Copy the guidance references into the project, version-stamped, with a drift check — rejected because it reintroduces an ageable duplicate and the multi-file copy problem, and requires a re-run or CI wiring to stay current; kept as a deferred fallback for non-executing tools (spec Deferred).
  - Symlink the project's skill directory to the guidance inside the installed package — rejected because symlinks are fragile on Windows and in some CI checkouts, and resolve-indirection already gives the zero-drift benefit (spec Deferred).
  - An MCP server serving the guidance — rejected because MCP is for live data and tool access, not static "how to use this library" instructions, and is far heavier to build and host (research report, option O5).
- **Linked technical notes:** T1
- **Driven by findings:** —
- **Dependent decisions:** D3, D4, D6, D11, D13
- **Referenced in spec:** Outcome, Actors and Triggers, Primary Flow, Out of Scope

### D2: Co-locate the guidance inside yuio

- **Question:** Where does the guidance ship from — bundled inside the yuio package, or as a separate distribution?
- **Decision:** Bundle the skill, its guidance, and its index inside the yuio package itself, so an installed yuio always carries the skill and guidance for its own version.
- **Rationale:** Co-location is what makes resolve-indirection work: because the skill and guidance travel with the library, resolve can always find guidance that matches the installed version, and upgrading yuio upgrades both in lockstep with no second release to coordinate. This directly answers the content specification's deferred open item on where the skill is distributed.
- **Evidence:** User input ("module in yuio.ext" with bundled data). Research report (option O1 — ship inside yuio for exact-version coupling; the standalone-package alternative, option O6, trades exact-version coupling for an independent release cadence the user did not want). Codebase: yuio already bundles committed generated data (`yuio/_complete/`, `yuio/_dist/`) into the wheel via setuptools-scm's git file finder, so a new bundled directory ships the same way, provided its files are tracked in git (`pyproject.toml`, no explicit package-data config). This resolves `docs/plans/yuio-agent-skill/feature-specification.md` OI-1.
- **Rejected alternatives:**
  - A separate PyPI package pinned to a yuio version range — rejected because it guarantees only a compatible range, not the exact-version match asked for, and adds a second package to release in lockstep (research report, option O6).
- **Linked technical notes:** —
- **Driven by findings:** —
- **Dependent decisions:** D1, D11, D13
- **Referenced in spec:** Actors and Triggers, Edge Cases and Failure Modes, Coordinations, Out of Scope

### D3: Version-keyed materialization for packaged installs

- **Question:** When yuio's files are not available as real files on disk (a wheel/zipimport install, where the bundle lives inside a zip), where does resolve put the guidance so it can return a usable, stable location?
- **Decision:** The determining factor is whether a real on-disk path to the bundle is available, not the install method by name. When one is available (source and editable/development installs), resolve returns it directly. When one is not (a zip-backed install), resolve materializes the guidance once per yuio version into a stable, version-keyed location, and returns that; it reuses the location on later calls rather than re-materializing.
- **Rationale:** A zip-backed install's contents are not guaranteed to exist as real files, so resolve must produce a real path for the assistant to read. Keying the materialized location to the yuio version makes it stable across calls and across a work session (unlike a fresh throwaway location each call), so the assistant can rely on the path, and it re-materializes only when the installed version changes. Framing the split by "real path available or not" rather than "source vs wheel" keeps editable/development installs — a common case, including yuio's own dev loop — on the direct-path branch instead of reading as an unhandled third case.
- **Evidence:** User input ("stable version-keyed cache dir under temp root"), with the pattern pointed to in `vhs.default_cache_path` (`~/p/python-vhs/vhs/__init__.py`), which uses a named directory under `tempfile.gettempdir()` rather than an ephemeral one. The real-path-vs-zip read distinction already exists in `yuio/complete.py` (see D8), and that reader generalizes to editable installs; the standard library's own resource-access API extracts zip resources to a temporary location for the same reason. Edge-case-explorer finding on editable installs (F12).
- **Rejected alternatives:**
  - A fresh temporary location on every resolve call — rejected because the path can be evicted mid-task and every call re-does the work.
  - Returning the in-zip path directly — rejected because it is not a readable filesystem path for zip-backed installs.
  - Branching by install-method name (source vs wheel) — rejected because it reads editable installs as an unhandled third case; the real criterion is whether a usable on-disk path exists.
- **Linked technical notes:** T1
- **Driven by findings:** F12
- **Dependent decisions:** —
- **Referenced in spec:** Primary Flow, Coordinations

### D4: Operations: install, check, resolve

- **Question:** What operations should the command expose in the first version?
- **Decision:** Three: install and check for the developer, and resolve for the assistant at runtime. install is idempotent and overwrites, so it also serves as refresh. No separate update or uninstall.
- **Rationale:** install and check cover the developer's whole need — set the skill up, and verify it in CI. resolve is the runtime hook the resolve-indirection depends on. A distinct update is unnecessary because install already refreshes; uninstall has no named need yet.
- **Evidence:** User input (operations = install + check; resolve added by the resolve-indirection pivot). The idempotent-overwrite posture matches how yuio's completion installer writes generated files.
- **Rejected alternatives:**
  - Full lifecycle (install, check, update, uninstall) — rejected under the simpler-version test; install's overwrite covers refresh and there is no named need for the rest (spec Deferred).
  - install only, no check — rejected because it leaves "stays in sync" unverifiable and gives CI nothing to gate on.
- **Linked technical notes:** —
- **Driven by findings:** —
- **Dependent decisions:** D6
- **Referenced in spec:** Outcome, User Interactions, Edge Cases and Failure Modes

### D5: Install target by flag or prompt

- **Question:** How does install decide which directory to write the skill into, given that AI tools read skills from different locations?
- **Decision:** Accept the target directory as a command flag; if it is not given and the command is running interactively, ask for it. When it is not given and the command cannot ask (a non-interactive context), stop with a clear message that a target is required. The written skill is agnostic to which tool reads it.
- **Rationale:** There is no single correct skill directory across tools, and hardcoding one tool's location would be wrong for the others. Taking it as a flag suits scripting and CI, and prompting when it is omitted suits an interactive first run — which is idiomatic for yuio, an interactive CLI framework. The developer, who knows which tools they use, chooses. Prompting must degrade to a clear failure where no terminal is available, because install can run in CI or be bootstrapped by an assistant.
- **Evidence:** User input ("accept via CLI flags; if not given, ask()"). Interactive prompting is a core yuio capability (`yuio.io`), so this dogfoods the library; that same capability raises a user-facing error in a non-interactive context (`yuio/io.py:1527`), which is the behavior the non-interactive edge cases require rather than a raw exception. Edge-case-explorer findings on non-interactive install and check (F5, F6).
- **Rejected alternatives:**
  - A hardcoded per-tool default (for example, always Claude's directory) — rejected because it is wrong for every other named tool.
  - Always require an explicit target — rejected because it makes the common first-run case less convenient with no benefit.
- **Linked technical notes:** —
- **Driven by findings:** F5, F6, F10
- **Dependent decisions:** —
- **Referenced in spec:** Primary Flow, Edge Cases and Failure Modes, Coordinations

### D6: check verifies the pointer and that guidance resolves

- **Question:** What does the check operation actually verify, given that the guidance is resolved live?
- **Decision:** check verifies three things against a given target: that the skill is present; that it matches the current form the installed yuio ships (so a stale skill from an older yuio, or a hand-edited one, is reported as not current, distinguishing "never installed" from "installed but stale or modified"); and that resolve succeeds for the installed yuio, so a green check means guidance is actually resolvable, not merely that a file exists. It does not compare guidance content (resolved live, cannot drift in the project), and it cannot confirm the host activates the skill or that the assistant runs resolve — it states those limits rather than implying end-to-end delivery. In a non-interactive context it requires the target to be given and fails clearly otherwise, never prompting.
- **Rationale:** Under resolve-indirection (D1) the only artifact in the project is the small skill. Confirming only its presence would give a false green: a skill can be present while resolve returns nothing (a later yuio downgrade or a broken bundle), or while the skill itself is a stale or hand-edited form. Adding the resolve probe and the current-form comparison makes check a meaningful CI gate, and stating the limits keeps it from being read as a guarantee that the assistant received guidance — which check cannot observe.
- **Evidence:** Derived from D1 and D4 — with no copied content, the failure surface is the skill's presence and currency plus whether resolve works. The research report frames the copy-plus-content-check model as the alternative this design removes the need for. Junior-developer and edge-case-explorer findings on the false green, the current-form basis, and non-interactive check (F3, F6, F11).
- **Rejected alternatives:**
  - Verify only that the skill file is present ("pointer-presence-only") — rejected because it passes while resolve fails or while the skill is stale or hand-edited, a false green for a broken delivery.
  - Compare the installed guidance content against the library (the copy-model drift check) — rejected because there is no copied content to compare; it is inapplicable under resolve-indirection.
- **Linked technical notes:** —
- **Driven by findings:** F3, F6, F11
- **Dependent decisions:** —
- **Referenced in spec:** Outcome, Alternate Flows and States, Edge Cases and Failure Modes, User Interactions

### D13: The installed skill is the bundled pointer

- **Question:** The file install writes is what the host tool reads to decide whether to activate the skill on a yuio task, so it must carry activation metadata (a name and a triggering description) and a body that tells the assistant how to reach the guidance. Who authors that text — this delivery feature, or the content feature?
- **Decision:** The installed skill is a small pointer skill authored by the content feature and bundled inside yuio; install writes that bundled skill out verbatim rather than generating its metadata or body. The content feature owns the activation metadata (matching yuio tasks), the interpreter-aware instruction to run resolve, and the guidance and its index. This delivery feature owns shipping and writing that skill, resolving the guidance, and checking the installed copy against the bundled form.
- **Rationale:** Under resolve-indirection the guidance is not in the installed file, but the file still needs correct activation metadata or the host never fires it — defeating the feature. That metadata is a content concern: the content specification already defines when the skill should activate (its yuio-specific-signal decision), and splitting authorship (delivery inventing the trigger text, content owning the guidance) would risk the two drifting. Bundling the pointer skill alongside the guidance (D2) makes install a writer, not an author, and gives check a concrete "current form" to compare against (D6).
- **Evidence:** Junior-developer finding that the activation-metadata seam was unassigned and blocks building the install output (F1). The interpreter-aware instruction in the bundled skill's body conveys the project-interpreter requirement as prevention (F4). Consistent with D2 (co-location) and with the content specification's activation decision (`docs/plans/yuio-agent-skill/decision-log.md#d10-activation-requires-a-yuio-specific-signal`).
- **Rejected alternatives:**
  - This delivery feature generates the skill's metadata and body itself — rejected because the trigger text is a content concern the content feature already owns, and split authorship would let the installed skill's activation drift from the guidance it points at.
- **Linked technical notes:** —
- **Driven by findings:** F1, F4
- **Dependent decisions:** —
- **Referenced in spec:** Outcome, Actors and Triggers, Primary Flow, Coordinations, Out of Scope
</content>
</invoke>
