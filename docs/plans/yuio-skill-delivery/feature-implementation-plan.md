# Feature Implementation Plan: yuio AI Skill Delivery

<!-- A `python -m yuio.ext.ai` command that installs a bundled pointer skill into a project and resolves version-matched guidance live from the installed yuio. Implementation posture: buildable slice first (reader extraction, package skeleton, install/check, resolve core against a placeholder bundle), with the final wheel-inclusion wiring and live content read blocked only on the content feature's OI-1. -->

<!--
Decision records live in [artifacts/implementation-decision-log.md](artifacts/implementation-decision-log.md);
round-by-round history lives in [artifacts/implementation-iteration-history.md](artifacts/implementation-iteration-history.md).
Spec-stage decisions D1–D13 and technical note T1 are inherited ground truth, cited but not re-opened.
Implementation decisions use the hyphenated D-N form. Inline `([D-N](...))` links mark non-obvious
choices only, not every sentence.
-->

## Source Specification

- **Feature specification:** [feature-specification.md](feature-specification.md)
- **Specification decision log:** [artifacts/decision-log.md](artifacts/decision-log.md)
- **Specification team findings:** [artifacts/team-findings.md](artifacts/team-findings.md)
- **Specification technical notes:** [artifacts/feature-technical-notes.md](artifacts/feature-technical-notes.md)
- **Implementation discovery notes:** [artifacts/.discovery-notes.md](artifacts/.discovery-notes.md)
- **Paired content feature (bundle producer):** [../yuio-agent-skill/feature-implementation-plan.md](../yuio-agent-skill/feature-implementation-plan.md)
- **Specification decisions this plan inherits:** D1, D2, D3, D4, D5, D6, D7, D8, D9, D11, D12, D13, and technical note T1 (D10 is the plan-artifacts location only).
- **Specification open items this plan must respect or resolve:** OI-1 (the guidance index-entry-point contract, bundle layout, and the installed skill's text — owned by the content feature).

## Outcome

`yuio/ext/ai` exists as a runnable package: `python -m yuio.ext.ai install` writes the bundled pointer skill into a developer-named directory, `check` verifies (in a CI-runnable form) that the skill is present, current, and resolvable, and `resolve` emits the version-matched guidance-index path an AI assistant reads at task time. The guidance is read live from the installed yuio — a real on-disk path for source and editable installs, an atomically materialized version-keyed path for wheel installs — so it always matches the installed version with nothing copied into the project to age.

## Context

- **Driving constraint:** Readiness, not a date. The specification (D1–D13, T1) is settled and the two round-1 specialists converged; the reader mechanic being reused is live code (`yuio/complete.py`, 2 changes in 90 days). Building now turns the settled design into a shippable buildable slice; only the final wiring waits on the content feature.
- **Stakeholders:** the **developer** of a yuio-dependent project (runs install/check; wires check into CI); the **AI coding assistant** (runs resolve at task time; needs an unambiguous machine-readable path); the **yuio maintainer** (owns the new package and the wheel-inclusion guarantee); the **content feature** (owns producing the bundle at `yuio/ext/ai/_data/` and the index contract — OI-1).
- **Future-state concern:** wheel inclusion of the bundle is the load-bearing packaging invariant — under either production method the `_data/` dir can silently ship empty, so the empirical `uv build` check must guard it on every release ([D-5](artifacts/implementation-decision-log.md#d-5-fix-the-bundle-read-path-defer-the-production-method-xy)). The version-keyed materialization cache accumulates one dir per yuio version under the temp root; cleanup stays spec-deferred until measured to matter.
- **Out-of-scope boundary:** authoring the bundled skill's text, the guidance content, or the index format (content feature, spec [D13](artifacts/decision-log.md#d13-the-installed-skill-is-the-bundled-pointer)); choosing or fixing the distribution home (OI-1, kept deferred by user input — [D-5](artifacts/implementation-decision-log.md#d-5-fix-the-bundle-read-path-defer-the-production-method-xy)); a copy-based delivery fallback, symlink mode, update/uninstall operations, multi-target install, and materialization cleanup (all spec Deferred).

## Team Composition and Participation

Both specialists ran on Opus; the round cap for a Small feature is 1 (single parallel review). Full round detail: [artifacts/implementation-iteration-history.md](artifacts/implementation-iteration-history.md).

| Specialist | Status | Key Input |
|------------|--------|-----------|
| `project-manager` | Coordinator | Aggregated R1, resolved OQ-1 by user input and the rest by evidence/convergence, synthesized this plan. |
| `software-architect` | Active | Package layout + resolve-core-reused-by-check, `_pkg_data` extraction keeping existing logic, atomic version-keyed materialization, read-path fix with production deferred (R1 CL-1..CL-5, CL-7, CL-8, CL-10, CL-13; A1–A4). |
| `junior-developer` | Reframer (Active) | Buildable-slice framing, the zip-path characterization safety net, non-interactive public-signal detection, the cross-plan ownership seam (R1 CL-5, CL-6, CL-9, CL-11, CL-12). |

## Implementation Approach

The work is a package built mostly ahead of the content contract, then wired to real content once OI-1 lands. Everything except resolve's live read of real content and the final wheel-inclusion step is buildable now against a placeholder `_data/`.

### Architecture and Integration Points

`yuio/ext/ai` is a **package**, not a single module ([D-1](artifacts/implementation-decision-log.md#d-1-package-layout-with-thin-adapters-over-a-return-or-raise-resolve-core)):

- `yuio/ext/ai/__init__.py` — a `@app` root, three thin `App.subcommand` adapters (`install`, `check`, `resolve`), and the install/check helpers. Adapters only parse, prompt, print, and exit; they own no control flow beyond that.
- `yuio/ext/ai/__main__.py` — `main.run()`, so `python -m yuio.ext.ai …` works (precedent: `yuio/dbg.py`).
- `yuio/ext/ai/_resolve.py` — the core `resolve_guidance() -> pathlib.Path`, returning a value or raising a typed `yuio.app.AppError`. `check` calls this core directly, giving it two real callers on day one ([D-1](artifacts/implementation-decision-log.md#d-1-package-layout-with-thin-adapters-over-a-return-or-raise-resolve-core)). The index entry point resolve returns and verifies lives in **one named constant** here, filled when OI-1 lands ([D-8](artifacts/implementation-decision-log.md#trivial-decisions)).
- `yuio/ext/ai/_data/` — the bundle read path, fixed here; the content feature produces its contents, and how it is produced (X/Y) is deferred ([D-5](artifacts/implementation-decision-log.md#d-5-fix-the-bundle-read-path-defer-the-production-method-xy)).

The zip-vs-disk reader is lifted out of `yuio/complete.py:1898-1909` into a new private top-level module `yuio/_pkg_data.py` with functions parameterized on a package-relative path — `real_path(rel)`, `read_text(rel)`, and a new `extract_tree(rel, dest)` — preserving the `yuio/` zip prefix; `complete._read_script` becomes a one-line delegator so its four callers and the `test/completers/` golden outputs are untouched ([D-2](artifacts/implementation-decision-log.md#d-2-extract-the-package-data-reader-into-a-shared-module)). `extract_tree` (directory-tree extraction from the zip) is new code — the existing reader reads a single file. No `[tool.setuptools]` package-data config is added; the `yuio/ext/ai/` code files ride setuptools_scm's git file finder as `yuio/_complete/` and `yuio/py.typed` do ([D-9](artifacts/implementation-decision-log.md#trivial-decisions)).

### Data Model and Persistence

No schema or database. Two on-disk artifacts:

- **The written skill** — install writes the bundled pointer skill into the developer's target directory; overwrite-on-reinstall (spec [D4](artifacts/decision-log.md#d4-operations-install-check-resolve)); directory creation is all-or-nothing with no partial artifact on failure (spec [D5](artifacts/decision-log.md#d5-install-target-by-flag-or-prompt)).
- **The materialization cache** — for zip installs only, `resolve` materializes the bundle once per `yuio.__version__` into a stable version-keyed directory under the system temp root (the `vhs.default_cache_path` pattern), published by an atomic `os.replace` from a same-filesystem sibling so no partial location is ever observed ([D-4](artifacts/implementation-decision-log.md#d-4-atomic-version-keyed-materialization-with-no-lock-and-distinct-failure-modes)). This is the only durable state resolve creates; it is ephemeral (temp root), keyed to version, and reused across calls. Cleanup of superseded-version dirs is spec-deferred.

### Runtime Behavior

- **install:** resolve target from flag; if absent and a TTY is present, prompt; if absent and non-interactive, stop with a clear "target required" message and write nothing ([D-6](artifacts/implementation-decision-log.md#d-6-non-interactive-handling-detect-and-message-for-install-target-required-for-check)). Non-interactivity is detected via the public `yuio.term.get_tty()` (or catching `UserIoError`), not the private `_can_query_user`. If the installed yuio carries no bundle, write nothing and report guidance unavailable (spec [D2](artifacts/decision-log.md#d2-co-locate-the-guidance-inside-yuio)).
- **check:** requires the target (never prompts; CI-safe — [D-6](artifacts/implementation-decision-log.md#d-6-non-interactive-handling-detect-and-message-for-install-target-required-for-check)); reports present-and-current-and-resolvable, not-installed, stale-or-modified, or guidance-unresolvable by comparing the installed skill against the current bundled form and calling the core `resolve_guidance()` directly ([D-1](artifacts/implementation-decision-log.md#d-1-package-layout-with-thin-adapters-over-a-return-or-raise-resolve-core), spec [D6](artifacts/decision-log.md#d6-check-verifies-the-pointer-and-that-guidance-resolves)); exits 0 on green, 1 otherwise.
- **resolve:** returns the real on-disk path directly for source and editable/development installs; otherwise materializes per [D-4](artifacts/implementation-decision-log.md#d-4-atomic-version-keyed-materialization-with-no-lock-and-distinct-failure-modes). Never returns a location whose index it has not verified (spec [F7](artifacts/team-findings.md#f7-a-present-but-broken-guidance-index-had-no-defined-behavior)/[D11](artifacts/decision-log.md#d11-resolve-returns-the-guidance-index)). "Guidance unavailable" and "cannot prepare location" are distinguishable failures ([D-4](artifacts/implementation-decision-log.md#d-4-atomic-version-keyed-materialization-with-no-lock-and-distinct-failure-modes), spec [F8](artifacts/team-findings.md#f8-resolve-had-no-defined-behavior-when-it-cannot-prepare-the-location)).

### External Interfaces

- **CLI machine-output contract:** on success `resolve` prints only the guidance-index path to stdout; `yuio.io` routes all human-readable notes and errors to stderr (`yuio/io.py:594`), and `App.run` maps success to exit 0 and a raised `AppError` to exit 1 (`yuio/app.py:1294`), so an automated caller tells a path from a message by channel and exit code with no extra plumbing ([D-7](artifacts/implementation-decision-log.md#trivial-decisions), spec [D11](artifacts/decision-log.md#d11-resolve-returns-the-guidance-index)).
- **Bundle-read seam (inbound from the content feature):** this package reads whatever the content feature places at `yuio/ext/ai/_data/`; it does not author that content ([D-5](artifacts/implementation-decision-log.md#d-5-fix-the-bundle-read-path-defer-the-production-method-xy), spec [D13](artifacts/decision-log.md#d13-the-installed-skill-is-the-bundled-pointer)).

## Decomposition and Sequencing

Buildable slice = units 1–4; unit 5 is blocked only on the content feature's OI-1.

| # | Work Unit | Delivers | Depends On | Verification |
|---|-----------|----------|------------|--------------|
| 1 | `_pkg_data` extraction + characterization test | `yuio/_pkg_data.py` (`real_path`/`read_text`/`extract_tree`); `complete._read_script` delegates | — | Existing `test/completers/` golden tests still pass; new characterization test drives a real `zipimporter` and asserts zip-read parity ([D-2](artifacts/implementation-decision-log.md#d-2-extract-the-package-data-reader-into-a-shared-module), [D-3](artifacts/implementation-decision-log.md#d-3-characterization-test-and-behavior-preserving-delegation-for-the-reader-extraction)) |
| 2 | Package skeleton + install + check-presence | `yuio/ext/ai/{__init__,__main__}.py`; install (flag/prompt/non-interactive-fail); check present/not-installed/stale-or-modified | 1 | `python -m yuio.ext.ai` smoke (unknown-subcommand); install/check non-interactive tests ([D-1](artifacts/implementation-decision-log.md#d-1-package-layout-with-thin-adapters-over-a-return-or-raise-resolve-core), [D-6](artifacts/implementation-decision-log.md#d-6-non-interactive-handling-detect-and-message-for-install-target-required-for-check)) |
| 3 | resolve core | `_resolve.py`: real-path branch + version-keyed atomic materialization against a placeholder `_data/`; index-verify wired to the named constant | 1, 2 | Unit tests per branch (real-path, materialize, reuse-existing, cannot-prepare, missing/broken index) ([D-4](artifacts/implementation-decision-log.md#d-4-atomic-version-keyed-materialization-with-no-lock-and-distinct-failure-modes), [D-8](artifacts/implementation-decision-log.md#trivial-decisions)) |
| 4 | check's resolve-probe | check also confirms resolve succeeds; full four-state report + exit codes | 3 | check reports guidance-unresolvable and exits 1 when resolve fails ([D-1](artifacts/implementation-decision-log.md#d-1-package-layout-with-thin-adapters-over-a-return-or-raise-resolve-core), spec [D6](artifacts/decision-log.md#d6-check-verifies-the-pointer-and-that-guidance-resolves)) |
| 5 | **Blocked on OI-1** — content wiring | Wheel-inclusion wiring for the chosen X/Y method; resolve's live read of real content; end-to-end acceptance | Content OI-1 | Empirical `uv build` wheel inclusion of `_data/`; end-to-end install→resolve→read ([D-5](artifacts/implementation-decision-log.md#d-5-fix-the-bundle-read-path-defer-the-production-method-xy), [D-8](artifacts/implementation-decision-log.md#trivial-decisions)) |

## RAID Log

<!-- Issues sub-table omitted: units 1–4 have no active blocker at synthesis, and unit 5's dependency on the content feature's OI-1 is tracked under Dependencies and Open Items rather than as a present blocker — a genuine judgment, not a skipped step. -->

### Risks

| ID | Risk | Likelihood | Severity | Blast Radius | Reversibility | Owner | Mitigation |
|----|------|------------|----------|--------------|---------------|-------|------------|
| R1 | Silent wheel omission of the bundle — under Y an untracked `_data/` ships nothing; under X a generated `_data/` needs explicit inclusion the git finder will not add | Medium | High (resolve returns nothing on every wheel install) | All wheel/zipimport installs | Reversible — caught before release | software-architect / content feature | Empirical `uv build` wheel-inclusion check in Definition of Done and CI, for whichever X/Y method is chosen ([D-5](artifacts/implementation-decision-log.md#d-5-fix-the-bundle-read-path-defer-the-production-method-xy), [D-9](artifacts/implementation-decision-log.md#trivial-decisions)) |
| R2 | Predictable shared temp path — the version-keyed cache under the world-readable system temp root is a predictable path a co-user could pre-create or poison on a multi-user host | Low | Medium (tampered local guidance) | Multi-user hosts only | Reversible — per-user cache or ownership check can be added | software-architect | Matches the `vhs` precedent; mitigation deferred (see Security Posture). Flag an `adversarial-security-analyst` pass if a multi-user host becomes a target ([D-4](artifacts/implementation-decision-log.md#d-4-atomic-version-keyed-materialization-with-no-lock-and-distinct-failure-modes)) |

### Assumptions

| ID | Assumption | What Changes If Wrong | Verifier | Status |
|----|------------|-----------------------|----------|--------|
| A1 | The `yuio/ext/ai/` code files ride setuptools_scm's git finder + auto-discovery into the wheel, as `_complete`/`py.typed` do | New `.py` files or `_data/` ship missing; resolve/install fail on wheel installs | `uv build` + inspect the built wheel | Open (verified at build time — R1) |
| A2 | The content feature ships a single readable index entry point in the bundle (spec OI-1) | resolve's verify-and-return target is undefined; unit 5 cannot be wired | Content feature (OI-1) | Open (content-feature dependency) |
| A3 | Editable/development installs expose a real on-disk bundle path and take resolve's direct-path branch | Editable installs read as an unhandled third case, forcing needless materialization | `yuio/complete.py:1898-1909` on-disk branch; spec [F12](artifacts/team-findings.md#f12-editabledevelopment-installs-read-as-an-unhandled-third-case)/[T1](artifacts/feature-technical-notes.md#t1-version-keyed-guidance-materialization) | Verified (codebase) |

### Dependencies

| ID | Dependency | Owner | Status |
|----|------------|-------|--------|
| Dep1 | Content feature's bundle + index-entry-point contract (spec OI-1) | yuio Agent Skill (content) feature | Open — blocks unit 5 only |
| Dep2 | Chosen production method X or Y, which fixes the wheel-inclusion wiring | Content feature | Open — blocks unit 5's packaging step ([D-5](artifacts/implementation-decision-log.md#d-5-fix-the-bundle-read-path-defer-the-production-method-xy)) |

## Testing Strategy

Sourced from the round-1 convergence (software-architect A2/A3, junior-developer F-C/OQ-3).

- **Observable behaviors to test:** install targeting and non-interactive "target required" fail; check's four states (present-and-current-and-resolvable / not-installed / stale-or-modified / guidance-unresolvable) with correct exit codes; resolve's five branches (real-path, materialize, reuse-existing, cannot-prepare, missing/broken index); the machine-output contract (stdout carries only the index path; notes and errors on stderr; success/failure by exit code); `python -m yuio.ext.ai` unknown-subcommand output.
- **Test doubles posture:** minimal, no loader mocks. The zip-read **characterization test** builds a real temp zip and constructs a real `zipimport.zipimporter`, asserting parity with the on-disk read — the safety net for the extraction and for the new `extract_tree` ([D-3](artifacts/implementation-decision-log.md#d-3-characterization-test-and-behavior-preserving-delegation-for-the-reader-extraction)). resolve branch tests use real temp dirs and a placeholder `_data/`; behavior-preserving delegation keeps the `test/completers/` golden outputs guarding the on-disk branch unchanged ([D-2](artifacts/implementation-decision-log.md#d-2-extract-the-package-data-reader-into-a-shared-module)).
- **Edge cases requiring coverage:** cleared / interrupted / simultaneous materialization all yield a complete location or a clear failure (atomic `os.replace`); unwritable or non-directory install target stops with no partial artifact; a too-old yuio (no bundle); a present-but-broken index.
- **Test levels:** unit (each resolve branch; install/check states; `_pkg_data` functions) → characterization (zip parity, [D-3](artifacts/implementation-decision-log.md#d-3-characterization-test-and-behavior-preserving-delegation-for-the-reader-extraction)) → smoke (`python -m yuio.ext.ai`, precedent `test/test_dbg.py`) → empirical build check (`uv build`, inspect wheel). Honor pyright-strict, ruff, and the `scripts/check_file_headers` MIT-header check on new `.py` files.

## Security Posture

The feature is a local developer CLI with no authentication, authorization, PII, network, or secrets surface — those are genuinely absent. One real surface exists: the version-keyed materialization cache lives under the world-readable system temp root at a predictable, version-derived path, so on a multi-user host a co-user could pre-create or poison that directory (RAID R2). Mitigation is **deferred**, matching the `vhs.default_cache_path` precedent this design follows; the atomic `os.replace` publish already prevents partial-state exposure but not a pre-poisoned target. A per-user cache dir or an ownership/permission check on the cache root is the mitigation to reach for **if a multi-user host becomes a target** — at which point an `adversarial-security-analyst` pass is warranted rather than building the mitigation speculatively now ([D-4](artifacts/implementation-decision-log.md#d-4-atomic-version-keyed-materialization-with-no-lock-and-distinct-failure-modes)).

<!-- Operational Readiness omitted: no deployment, service, rollout, feature flag, observability, SLO, scale, or runtime-cost surface — this is a `python -m` command a developer and CI invoke, not a running service. The one production-adjacent concern (wheel inclusion of the bundle) is a build-time packaging guarantee, tracked in RAID R1 and the Definition of Done, not an operational surface. A genuine absence, not a skipped step. -->

<!-- On-Call Resilience Posture omitted: no outbound calls, retries, queues, async paths, or long-running processes. The only concurrency concern — simultaneous resolve preparations — is a local-filesystem publish handled by atomic os.replace ([D-4]) and covered under Testing Strategy edge cases, not an on-call resilience surface. A genuine absence, not a skipped step. -->

## Definition of Done

- [ ] `yuio/_pkg_data.py` extracted with `real_path`/`read_text`/`extract_tree`; `complete._read_script` delegates in one line; existing `test/completers/` golden tests pass; a new characterization test drives a real `zipimporter` and asserts zip-read parity ([D-2](artifacts/implementation-decision-log.md#d-2-extract-the-package-data-reader-into-a-shared-module), [D-3](artifacts/implementation-decision-log.md#d-3-characterization-test-and-behavior-preserving-delegation-for-the-reader-extraction)).
- [ ] `python -m yuio.ext.ai` exposes install/check/resolve as subcommands over a return-or-raise core; unknown-subcommand smoke test passes ([D-1](artifacts/implementation-decision-log.md#d-1-package-layout-with-thin-adapters-over-a-return-or-raise-resolve-core)).
- [ ] install writes the bundled skill to the flag-or-prompted target; non-interactive with no target stops with a clear "target required" message and no partial artifact; missing bundle writes nothing ([D-6](artifacts/implementation-decision-log.md#d-6-non-interactive-handling-detect-and-message-for-install-target-required-for-check), spec [D5](artifacts/decision-log.md#d5-install-target-by-flag-or-prompt)).
- [ ] check requires a target, reports present-and-current-and-resolvable vs not-installed vs stale-or-modified vs guidance-unresolvable, exits 0/1, never prompts non-interactively ([D-1](artifacts/implementation-decision-log.md#d-1-package-layout-with-thin-adapters-over-a-return-or-raise-resolve-core), spec [D6](artifacts/decision-log.md#d6-check-verifies-the-pointer-and-that-guidance-resolves)).
- [ ] resolve returns a real on-disk path for source/editable installs and a version-keyed atomically materialized path for zip installs; never returns a location whose index it has not verified; guidance-unavailable and cannot-prepare-location are distinguishable ([D-4](artifacts/implementation-decision-log.md#d-4-atomic-version-keyed-materialization-with-no-lock-and-distinct-failure-modes), spec [D11](artifacts/decision-log.md#d11-resolve-returns-the-guidance-index)/[T1](artifacts/feature-technical-notes.md#t1-version-keyed-guidance-materialization)).
- [ ] resolve prints only the index path to stdout; notes and errors go to stderr; success/failure distinguishable by exit code ([D-7](artifacts/implementation-decision-log.md#trivial-decisions), spec [D11](artifacts/decision-log.md#d11-resolve-returns-the-guidance-index)).
- [ ] The index entry point is isolated to one named constant in `_resolve.py`, filled when content-feature OI-1 lands ([D-8](artifacts/implementation-decision-log.md#trivial-decisions)).
- [ ] `uv build` produces a wheel whose `yuio/ext/ai/` — and, per the chosen X/Y method, its `_data/` — is present, verified by inspecting the built wheel ([D-5](artifacts/implementation-decision-log.md#d-5-fix-the-bundle-read-path-defer-the-production-method-xy), R1).
- [ ] pyright-strict, ruff, and `scripts/check_file_headers` (MIT header on new `.py` files) all pass.
- [ ] Post-ship owner named: the yuio maintainer owns the package and the wheel-inclusion guarantee.

## Specialist Handoffs for Implementation

- **`software-architect`** — dispatch to own units 1–4 (the reader extraction, package skeleton, and resolve core); needs `yuio/complete.py:1898-1909`, `yuio/app.py` subcommand APIs, and `.discovery-notes.md`.
- **`test-engineer`** — dispatch alongside unit 1 for the zip-read characterization test and alongside unit 3 for the resolve-branch and install/check-state tests; needs the branch list under Testing Strategy and the `test/test_dbg.py` / `test/completers/` precedents.
- **`adversarial-security-analyst`** — dispatch only if a multi-user host becomes a target for the materialization cache (RAID R2); needs the cache-path design under [D-4](artifacts/implementation-decision-log.md#d-4-atomic-version-keyed-materialization-with-no-lock-and-distinct-failure-modes). Not needed for the buildable slice.
- **Content feature** — hand off unit 5 once OI-1 lands: the chosen production method (X/Y) and the index-entry-point contract, so the wheel-inclusion wiring and the named index constant are finalized.

## Deferred (YAGNI)

### File-locking / lockfile for concurrent resolve
- **Why deferred:** named anti-pattern — concurrency-hardening for a guarantee the atomic rename already provides. Spec F9 was downgraded to a no-partial-state property, which the sibling-temp + `os.replace` publish satisfies without a lock.
- **Reopen when:** a measured concurrent-corruption or partial-state failure that atomic rename does not cover.
- **Source:** R1 CL-9 (junior-developer YAGNI watch + software-architect A3). Larger version rejected under [D-4](artifacts/implementation-decision-log.md#d-4-atomic-version-keyed-materialization-with-no-lock-and-distinct-failure-modes).

### Cache-path environment override (a `YUIO_GUIDANCE_CACHE_PATH`-style knob)
- **Why deferred:** named anti-pattern — a speculative configuration knob no caller sets. The system temp root serves every known environment.
- **Reopen when:** a named environment needs the cache off the system temp root (e.g., a read-only temp with no writable alternative).
- **Source:** R1 (software-architect A4).

### Separate install/check module (`_install.py`)
- **Why deferred:** simpler-version test — a module split by symmetry only; each install/check helper has a single caller, so they live in `__init__.py`.
- **Reopen when:** a third caller of the install/check helpers appears.
- **Source:** R1 (software-architect A1). Related decision [D-1](artifacts/implementation-decision-log.md#d-1-package-layout-with-thin-adapters-over-a-return-or-raise-resolve-core).

### `GuidanceResolver` Protocol / interface over `resolve_guidance()`
- **Why deferred:** named anti-pattern — a single-implementation interface. One concrete resolver exists; the Rule of Three is not met.
- **Reopen when:** the deferred copy-fallback delivery path is reopened (spec Deferred), giving a second implementation.
- **Source:** R1 (software-architect A1/A3). Related decisions [D-1](artifacts/implementation-decision-log.md#d-1-package-layout-with-thin-adapters-over-a-return-or-raise-resolve-core), [D-4](artifacts/implementation-decision-log.md#d-4-atomic-version-keyed-materialization-with-no-lock-and-distinct-failure-modes).

## Open Items

- **OI-1 (inherited from the spec):** The guidance index-entry-point contract, the bundle layout, and the installed skill's text are owned by the content feature; this plan fixes only the read path `yuio/ext/ai/_data/` and isolates the index entry point to one named constant.
  - **Resolves when:** the content feature fixes the index-entry-point contract, authors the skill's text, and chooses production method X or Y.
  - **Blocks implementation:** Partially — units 1–4 (the buildable slice) do not depend on it; unit 5 (wheel-inclusion wiring for X/Y and resolve's live read of real content) is blocked until it lands ([D-5](artifacts/implementation-decision-log.md#d-5-fix-the-bundle-read-path-defer-the-production-method-xy), [D-8](artifacts/implementation-decision-log.md#trivial-decisions)).

## Summary

- **Outcome delivered:** a `python -m yuio.ext.ai` package that installs a bundled pointer skill and resolves version-matched guidance live from the installed yuio — real path for source/editable installs, atomic version-keyed materialization for wheels.
- **Team size:** 2 specialists (software-architect, junior-developer) + project-manager — see [artifacts/implementation-iteration-history.md](artifacts/implementation-iteration-history.md)
- **Rounds of facilitation:** 1 — see [artifacts/implementation-iteration-history.md](artifacts/implementation-iteration-history.md)
- **Decisions committed:** 9 (6 full, 3 trivial) — see [artifacts/implementation-decision-log.md](artifacts/implementation-decision-log.md)
- **Decisions settled by evidence:** 3 (D-1, D-2, D-4) — see [artifacts/implementation-decision-log.md](artifacts/implementation-decision-log.md)
- **Decisions settled by junior-developer reframing:** 2 (D-3, D-6) — see [artifacts/implementation-decision-log.md](artifacts/implementation-decision-log.md)
- **Decisions settled by user input:** 1 (D-5, OQ-1) — see [artifacts/implementation-decision-log.md](artifacts/implementation-decision-log.md)
- **Rejected alternatives recorded:** 16 — see [artifacts/implementation-decision-log.md](artifacts/implementation-decision-log.md)
- **YAGNI items deferred:** 4
- **Open items remaining:** 1 (OI-1, partially blocking — blocks only unit 5)
- **Recommendation:** Ship as planned — begin the buildable slice at unit 1 (`_pkg_data` extraction + characterization test); OI-1 blocks only unit 5.
