# Feature Specification: yuio AI Skill Delivery

A yuio command that installs a small AI skill into a project and, at task time, resolves the deep guidance live from the installed yuio — so an AI coding assistant works from guidance that matches the exact yuio version the project has, with nothing copied that could go stale.

## Outcome

A developer working in a project that depends on yuio runs one command and gets a small yuio skill placed where their AI coding assistant looks for skills. From then on, when the assistant works on a yuio task and runs the skill's resolve step, it obtains guidance that matches the exact yuio version installed in that project. The match holds because the guidance is resolved live from the installed library at task time, not copied into the project and left to age ([D1](artifacts/decision-log.md#d1-resolve-indirection-as-the-delivery-mechanism)). Two conditions outside this command's control gate the payoff — the host tool must activate the installed skill, and the assistant must actually run the resolve step — and where they hold, the guidance is current by construction ([D13](artifacts/decision-log.md#d13-the-installed-skill-is-the-bundled-pointer)). The developer can also confirm, in a form a CI job can run, that the skill is installed, current, and resolvable ([D4](artifacts/decision-log.md#d4-operations-install-check-resolve), [D6](artifacts/decision-log.md#d6-check-verifies-the-pointer-and-that-guidance-resolves)).

## Actors and Triggers

- **Actors**
  - **Developer of a yuio-dependent project** (primary) — runs the install and check operations to set the skill up and keep it honest.
  - **AI coding assistant** (runtime consumer) — runs the resolve operation while working a yuio task, because the installed skill tells it to.
  - The author of the guidance *content and the installed skill's own text* is a separate concern (the yuio Agent Skill feature); this feature ships and writes what that feature authors ([D13](artifacts/decision-log.md#d13-the-installed-skill-is-the-bundled-pointer)).
- **Triggers**
  - **install / check** — the developer runs the command by hand during setup, or wires check into CI or a pre-commit step.
  - **resolve** — the assistant runs it at task time, following the instruction in the installed skill ([D1](artifacts/decision-log.md#d1-resolve-indirection-as-the-delivery-mechanism)).
- **Preconditions**
  - yuio is installed in the environment the command runs in, and that environment's interpreter is the one invoked ([D12](artifacts/decision-log.md#d12-run-with-the-project-interpreter)).
  - The installed yuio carries the bundled skill and guidance ([D2](artifacts/decision-log.md#d2-co-locate-the-guidance-inside-yuio), [D13](artifacts/decision-log.md#d13-the-installed-skill-is-the-bundled-pointer)); an older yuio without them is handled as an edge case.

## Primary Flow

**Developer sets the skill up:**

1. The developer runs the install operation, optionally naming the target directory. If they do not name one and the command is running interactively, it asks for the directory; if it is running where it cannot ask, it stops and reports that a target is required ([D5](artifacts/decision-log.md#d5-install-target-by-flag-or-prompt)).
2. The command writes the bundled skill — authored inside the yuio it is installed from — into that directory. That skill carries the activation metadata the host tool uses to fire it on yuio tasks, and a body instructing the assistant to run yuio's resolve operation with the project's interpreter and read the index resolve returns; the command does not invent this text ([D1](artifacts/decision-log.md#d1-resolve-indirection-as-the-delivery-mechanism), [D12](artifacts/decision-log.md#d12-run-with-the-project-interpreter), [D13](artifacts/decision-log.md#d13-the-installed-skill-is-the-bundled-pointer)).
3. The command reports where it wrote the skill, and that the developer is responsible for that being a directory their AI tool reads.

**The assistant uses it, later (the payoff):**

4. On a yuio task, the host activates the installed skill and the assistant runs the resolve operation as instructed ([D1](artifacts/decision-log.md#d1-resolve-indirection-as-the-delivery-mechanism)).
5. resolve locates the guidance for the installed yuio. When the package's files are available as real files on disk it returns that path; otherwise it makes them available at a stable location tied to that yuio version and returns that location ([D3](artifacts/decision-log.md#d3-version-keyed-materialization-for-packaged-installs), [T1](artifacts/feature-technical-notes.md#t1-version-keyed-guidance-materialization)).
6. resolve emits the location of the guidance index as its sole machine-readable success output; a failure is reported so the assistant can tell it apart from a path ([D11](artifacts/decision-log.md#d11-resolve-returns-the-guidance-index)). The assistant reads the index and pulls only the topic files the task needs, following the guidance's own navigation.
7. Because the guidance came straight from the installed library, it matches that library's version, and there is no copy in the project to keep in sync ([D1](artifacts/decision-log.md#d1-resolve-indirection-as-the-delivery-mechanism)).

## Alternate Flows and States

### Developer checks the skill
- **Entry condition:** the developer, or a CI job, runs the check operation against a target directory.
- **Sequence:** check reports whether the skill is present in the target directory, whether it matches the current form the installed yuio ships, and whether resolve succeeds for the installed yuio. It does not compare guidance content, because the content is resolved live and cannot drift in the project; and it cannot confirm that the host activates the skill or that the assistant chooses to run resolve — those are outside its reach ([D6](artifacts/decision-log.md#d6-check-verifies-the-pointer-and-that-guidance-resolves)).
- **Exit:** check exits with a success code when the skill is present, current, and resolvable, and a failure code otherwise, so a CI job can gate on it.

## Edge Cases and Failure Modes

| Condition | Required Behavior |
|-----------|-------------------|
| yuio is not importable in the invoked environment (for example, a system interpreter that lacks the project's yuio) | The command stops with a clear message that it must be run with the project's interpreter, where yuio is installed; it writes and returns nothing ([D12](artifacts/decision-log.md#d12-run-with-the-project-interpreter)). |
| The assistant must consume resolve's output automatically | On success, resolve emits only the guidance-index location as machine-readable output; human-readable notes and all failures are kept distinguishable from a success path (including by the command's exit status), so the assistant never ingests a message or error as if it were a path ([D11](artifacts/decision-log.md#d11-resolve-returns-the-guidance-index)). |
| The installed yuio predates the bundled skill or guidance | resolve reports that guidance is unavailable for this yuio version rather than returning a broken location; install reports the same and writes nothing, rather than writing a skill that would resolve to nothing ([D2](artifacts/decision-log.md#d2-co-locate-the-guidance-inside-yuio)). |
| The guidance bundle exists but its index is missing, empty, or unreadable | resolve reports guidance unavailable — the same observable outcome as a too-old yuio — and never returns a location it has not confirmed points at a readable index ([D11](artifacts/decision-log.md#d11-resolve-returns-the-guidance-index)). |
| resolve cannot prepare the guidance location (for example, the location it would materialize into is not writable) | resolve reports a clear failure, distinct from "guidance unavailable" and from a cleared location, and returns nothing ([T1](artifacts/feature-technical-notes.md#t1-version-keyed-guidance-materialization)). |
| A packaged install's resolved location was cleared, or a previous preparation was interrupted, or two runs prepare it at once | resolve never exposes a partially-prepared location; a repeat or simultaneous run yields a complete location or a clear failure, and running resolve again is always safe ([T1](artifacts/feature-technical-notes.md#t1-version-keyed-guidance-materialization)). |
| The install target directory does not exist | It is created; creation is all-or-nothing, leaving no partial directory on failure ([D5](artifacts/decision-log.md#d5-install-target-by-flag-or-prompt)). |
| The install target path is not a directory (for example, an existing file), or is not writable | install stops with a clear message and writes no partial artifact ([D5](artifacts/decision-log.md#d5-install-target-by-flag-or-prompt)). |
| install is invoked without a target flag where it cannot prompt (CI, a script, an assistant bootstrapping the skill) | install stops with a clear message that a target is required in this context, rather than hanging or failing with a raw error ([D5](artifacts/decision-log.md#d5-install-target-by-flag-or-prompt)). |
| check is invoked without a target where it cannot prompt | check requires the target to be given, and stops with a clear message when it is not — it never prompts or hangs in a non-interactive context ([D6](artifacts/decision-log.md#d6-check-verifies-the-pointer-and-that-guidance-resolves)). |
| A skill is already present in the target directory | install overwrites it; the skill is a generated artifact, not a hand-edited one ([D4](artifacts/decision-log.md#d4-operations-install-check-resolve)). |
| The installed skill differs from the current form the installed yuio ships — because it is stale (an older yuio wrote it) or was hand-edited | check reports it as not current, and distinguishes "never installed" from "installed but stale or modified" so the developer knows to reinstall ([D6](artifacts/decision-log.md#d6-check-verifies-the-pointer-and-that-guidance-resolves)). |
| check runs where no skill is installed | It reports the skill as not installed and exits with a failure code ([D6](artifacts/decision-log.md#d6-check-verifies-the-pointer-and-that-guidance-resolves)). |

## User Interactions

- **Affordances:** three operations — install (optional target directory; asks when omitted and able, fails clearly when it cannot), check (requires a target; CI-friendly), and resolve (assistant-facing; emits a path) ([D4](artifacts/decision-log.md#d4-operations-install-check-resolve)).
- **Feedback:** install reports the location it wrote to and that the developer owns whether that is a directory their tool reads; check reports present-and-current-and-resolvable, not installed, stale-or-modified, or guidance-unresolvable; resolve emits the guidance-index location as its sole machine-readable success output ([D6](artifacts/decision-log.md#d6-check-verifies-the-pointer-and-that-guidance-resolves), [D11](artifacts/decision-log.md#d11-resolve-returns-the-guidance-index)).
- **Error states:** an environment without yuio, guidance unavailable or a broken index, an unwritable or non-directory target, and a missing target where the command cannot prompt each produce a clear message and no partial artifact.

## Coordinations

| Coordinating System | Direction | Interaction | Ordering / Consistency Requirement |
|---------------------|-----------|-------------|-----------------------------------|
| The yuio Agent Skill content feature (the bundled skill, guidance, and index) | outbound (reads) | install writes the bundled skill the content feature authored; resolve reads the bundled guidance and returns its index. | The installed skill's activation metadata and body, the guidance, and the index are authored by the content feature and bundled in the installed yuio; this feature writes and returns them and does not invent them ([D2](artifacts/decision-log.md#d2-co-locate-the-guidance-inside-yuio), [D11](artifacts/decision-log.md#d11-resolve-returns-the-guidance-index), [D13](artifacts/decision-log.md#d13-the-installed-skill-is-the-bundled-pointer)). |
| The installed yuio library, by version | outbound (reads) | resolve makes available and returns guidance keyed to the installed yuio version. | The returned guidance matches the installed version; a version change changes what resolve returns and what the current installed-skill form is ([D3](artifacts/decision-log.md#d3-version-keyed-materialization-for-packaged-installs), [T1](artifacts/feature-technical-notes.md#t1-version-keyed-guidance-materialization)). |
| The consuming project's repository | outbound (writes) | install writes the bundled skill into a directory the developer chooses. | The developer chooses the directory by flag or prompt; the written skill is agnostic to which AI tool reads it ([D5](artifacts/decision-log.md#d5-install-target-by-flag-or-prompt)). |
| The host AI tool | (uncontrolled) | The host discovers the written skill and decides when to activate it. | Whether writing the skill into the named directory makes the host discover and activate it is outside this command's control; the command's contract ends at writing the skill ([D13](artifacts/decision-log.md#d13-the-installed-skill-is-the-bundled-pointer)). |

## Out of Scope

- Emitting an `AGENTS.md`, or any repository-level agent-configuration file — that is the consuming project maintainer's decision, not this command's ([D9](artifacts/decision-log.md#d9-no-agentsmd-emission)).
- Copying the guidance content into the project — the resolve-indirection deliberately avoids a copied duplicate that could age; a copy fallback is deferred (see Deferred) ([D1](artifacts/decision-log.md#d1-resolve-indirection-as-the-delivery-mechanism)).
- Authoring the installed skill's activation metadata or body, or the guidance content — all owned by the yuio Agent Skill feature; this feature ships and writes them ([D13](artifacts/decision-log.md#d13-the-installed-skill-is-the-bundled-pointer)).
- Making the host tool discover or activate the written skill, or guaranteeing that the assistant runs the resolve step — the command's contract ends at writing the skill and reporting where.
- Managing which AI tools a project uses, or how they discover skills, beyond writing to the directory the developer names.

This feature resolves the yuio Agent Skill specification's open item OI-1 (distribution home) by co-locating the skill and guidance inside yuio ([D2](artifacts/decision-log.md#d2-co-locate-the-guidance-inside-yuio)), and it reframes that specification's "assume the skill stays in sync" decision: content currency is now automatic at resolve time rather than assumed.

## Deferred (YAGNI)

### Copy-the-guidance fallback for tools that will not run commands
- **Why deferred:** evidence test — every AI coding tool named as a target (Claude Code, Cursor, Codex, the Gemini/Antigravity line, Copilot's agent) executes shell commands, so the resolve step is available to all of them. Building a second, copy-based delivery path now serves no named need and reintroduces the multi-file-copy drift problem the resolve design avoids.
- **Reopen when:** a target surface reads skills but cannot, or will not, execute a command, so the resolve step is unreachable for it — including a host that gates command execution behind a per-task human approval that makes automatic resolution impractical.
- **Source:** user input (resolve-only for v1); research report on cross-provider skill packaging; junior-developer finding on command-execution willingness (F3-adjacent, see team-findings).

### Symlink or in-place consumption mode
- **Why deferred:** simpler-version test — resolve-indirection already gives the zero-drift guarantee a symlink would, without the symlink's fragility on Windows and in some CI checkouts.
- **Reopen when:** resolve proves unworkable in an environment that can nonetheless follow a symlink reliably.
- **Source:** user input; research report (option O2).

### Distinct update and uninstall operations
- **Why deferred:** simpler-version test — install is idempotent and overwrites, which covers refresh; no named need yet for a separate update step or clean removal.
- **Reopen when:** clean removal is required, or a distinct update flow (for example, preserving a local edit) becomes a real need.
- **Source:** user input (operations = install + check).

### Cleanup of resolved-guidance materializations for superseded yuio versions
- **Why deferred:** evidence test — no measured evidence that leftover per-version materializations cause disk pressure.
- **Reopen when:** stale materializations are measured to accumulate and matter on real machines.
- **Source:** conversation (version-keyed materialization design); edge-case-explorer (orphaned-materialization observation).

### Installing into several AI tools' directories in one run
- **Why deferred:** simpler-version test — install targets one directory, which the developer names; multi-target writing adds surface with no named need.
- **Reopen when:** developers routinely install the skill into several tools at once and doing it per-tool is a real burden.
- **Source:** user input (target chosen by flag or prompt).

## Open Items

- **OI-1:** The guidance index format, the bundled content layout, and the installed skill's own text (activation metadata and body) are owned by the yuio Agent Skill (content) feature; this delivery feature assumes a single readable index entry point and an authored skill exist in the bundle.
  - **Resolves when:** the content feature fixes the index-entry-point contract and authors the installed skill's text.
  - **Blocks implementation:** Partially — resolve must know the index entry point to return and verify it, and install must know which bundled skill to write; install's targeting and check's presence logic do not depend on it.

## Summary

- **Outcome delivered:** a developer installs a small yuio skill that routes their AI assistant to version-matched guidance, resolved live from the installed library instead of copied.
- **Primary actors:** developers of yuio-dependent projects, and their AI coding assistants.
- **Decisions settled by evidence:** 5 — see [artifacts/decision-log.md](artifacts/decision-log.md)
- **Decisions settled by user input:** 8 — see [artifacts/decision-log.md](artifacts/decision-log.md)
- **Sub-agents consulted:** junior-developer, edge-case-explorer — see [artifacts/team-findings.md](artifacts/team-findings.md)
- **Key adjustments from review:** the installed skill is the content feature's bundled skill (resolving who owns its activation metadata); resolve's machine-output contract made explicit; check strengthened to also confirm resolve succeeds and to detect a stale or hand-edited skill; non-interactive failure modes for install and check pinned down; the source-versus-packaged distinction restated as "a real on-disk path is available or not" to cover editable installs.
- **Remaining open items:** 1
- **Technical notes:** 1 — see [artifacts/feature-technical-notes.md](artifacts/feature-technical-notes.md)
