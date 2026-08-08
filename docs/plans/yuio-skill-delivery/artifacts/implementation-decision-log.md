# Implementation Decision Log: yuio AI Skill Delivery

<!--
This file records every implementation decision committed while planning yuio AI Skill Delivery.
Behavioral and implementation statements live in [../feature-implementation-plan.md](../feature-implementation-plan.md) —
this file captures the question, rationale, evidence, and rejected alternatives for each decision.
Round-by-round history lives in [implementation-iteration-history.md](implementation-iteration-history.md).

Spec-stage decisions D1–D13 and technical note T1 are inherited ground truth, cited but not re-opened.
Implementation decisions use the hyphenated D-N form. The D-N counter is shared across the
trivial and full sections.
-->

## Trivial decisions

- D-7: Machine-output contract falls out of the framework — `resolve` prints only the guidance-index path to stdout, while `yuio.io` routes every human-readable note and error to stderr (`yuio/io.py:594`) and `App.run` maps success to exit 0 and a raised `AppError` to exit 1 (`yuio/app.py:1294`), so an automated caller distinguishes a path from a message by both channel and exit code with no extra output-plumbing code (spec [D11](decision-log.md#d11-resolve-returns-the-guidance-index) / [F2](team-findings.md#f2-resolves-machine-output-contract-was-unspecified)). — Referenced in plan: Implementation Approach (External Interfaces), Definition of Done.
- D-8: Index entry-point isolated to one named constant — the exact guidance-index entry point `resolve` returns and verifies is the content feature's still-open OI-1 contract, so it lives in a single named constant in `yuio/ext/ai/_resolve.py`, filled when that contract lands, keeping the rest of the module buildable now (spec OI-1). — Referenced in plan: Implementation Approach (Architecture and Integration Points), Decomposition and Sequencing, Open Items, Definition of Done.
- D-9: No `[tool.setuptools]` package-data config is added — wheel inclusion of the `yuio/ext/ai/` code files rides setuptools_scm's git file finder plus setuptools auto-discovery (as `yuio/_complete/` and `yuio/py.typed` do; `pyproject.toml:75` carries only `[tool.setuptools_scm]`); whether the `_data/` bundle also rides the git finder depends on the X/Y production method deferred under [D-5](#d-5-fix-the-bundle-read-path-defer-the-production-method-xy). — Referenced in plan: Implementation Approach (Architecture and Integration Points), RAID Log.

## Full decisions

### D-1: Package layout with thin adapters over a return-or-raise resolve core

- **Question:** How is `yuio/ext/ai` structured so `install`, `check`, and `resolve` share logic cleanly, and how does `check` obtain a resolve result without shelling out to its own subcommand?
- **Decision:** Ship `yuio/ext/ai` as a **package**, not a single module: `__init__.py` holds a `@app` root plus three thin `App.subcommand` adapters (parse / prompt / print / exit only) and the install and check helpers; `__main__.py` calls `main.run()`; `_resolve.py` holds the core `resolve_guidance() -> pathlib.Path` that returns a value or raises a typed `yuio.app.AppError`; `_data/` holds the bundle. `check` calls the **core** `resolve_guidance()` directly, so that core has two real callers on day one (the `resolve` adapter and `check`). `App.run` is `NoReturn` and owns exit codes; adapters never own control flow beyond parse/print.
- **Rationale:** Three subcommands over shared logic is more than the single-module `python -m yuio.dbg` shape stretches to; a package with a `@app` root and `App.subcommand` adapters is the framework's own idiom for exactly this. Splitting a return-or-raise core from thin adapters means `check`'s resolve-probe ([D6](decision-log.md#d6-check-verifies-the-pointer-and-that-guidance-resolves)/F3) reuses the same code path the assistant hits, with no subprocess and no output re-parsing, and gives the machine-output contract (D-7) for free because only the adapter prints. Trust class: codebase.
- **Evidence:** `yuio/app.py:1072-1106` (`App.subcommand` overloads), `yuio/app.py:1231` (`App.run(...) -> NoReturn`), `yuio/app.py:1294` (`AppError` → `sys.exit(1)`); `yuio/dbg.py` `__main__` precedent and `yuio/ext/sphinx/` as the ext-subpackage precedent (`.discovery-notes.md:23-24,26`). Spec [D6](decision-log.md#d6-check-verifies-the-pointer-and-that-guidance-resolves)/[F3](team-findings.md#f3-check-gave-a-false-green--present-file-did-not-mean-deliverable-guidance) require check to confirm resolve actually succeeds. R1 CL-1, CL-2 (software-architect A1, junior-developer converged).
- **Rejected alternatives:**
  - A single `yuio/ext/ai.py` module mirroring `dbg.py` — rejected because the `dbg` single-function `python -m` pattern does not carry three subcommands over shared logic; the `@app` + `App.subcommand` package form is the framework idiom (`yuio/app.py:1072-1106`).
  - Fat adapters that own resolution logic and exit codes — rejected because it duplicates logic across the `resolve` and `check` paths and re-implements the exit-code handling `App.run` already owns (`yuio/app.py:1231,1294`).
  - `check` invoking the `resolve` subcommand (subprocess or arg re-dispatch) and parsing its stdout — rejected because re-parsing the machine output re-introduces the ambiguity D-7 removes; calling the core directly is strictly simpler and shares one code path.
- **Specialist owner:** software-architect
- **Revisit criterion:** A fourth operation, or a second consumer of `resolve_guidance()` outside this package, appears and the return-or-raise core no longer fits its callers.
- **Dissent (if any):** None — junior-developer converged (R1).
- **Driven by rounds:** R1
- **Dependent decisions:** D-4, D-6, D-7
- **Referenced in plan:** Implementation Approach (Architecture and Integration Points; Runtime Behavior), Decomposition and Sequencing, Definition of Done, Deferred (YAGNI)

### D-2: Extract the package-data reader into a shared module

- **Question:** `resolve` must read the bundle from both a real on-disk install and a zip/wheel install, which is exactly what the completions generator already does. Reuse that logic (spec [D8](decision-log.md#d8-reuse-the-completions-package-data-reader)) or write a second reader — and how?
- **Decision:** Lift the zip-vs-disk logic out of `yuio/complete.py:1898-1909` into a new private top-level module `yuio/_pkg_data.py`, with functions parameterized on a package-relative path — `real_path(rel)`, `read_text(rel)`, and a new `extract_tree(rel, dest)` — preserving the `yuio/` zip prefix. `complete._read_script` becomes a one-line delegator so its four callers and the `test/completers/` golden outputs are untouched. Do **not** re-implement on `importlib.resources`. `extract_tree` (directory-tree extraction from the zip) is acknowledged **new code**: the existing reader reads a single file, and T1's materialization needs the whole bundle tree out of the zip.
- **Rationale:** The behavior must match the existing reader exactly, and duplicating it would let the two drift — spec [D8](decision-log.md#d8-reuse-the-completions-package-data-reader) settles reuse-not-duplicate. Factoring the tested-in-effect logic into a neutral module fixes the SRP/DIP smell (a data reader living inside the completions module) and centralizes the one zip mechanic. `importlib.resources` is rejected by D8's own reasoning: factor the existing logic, do not re-implement behavior on an untested path. `extract_tree` is the only genuinely new surface and is named as such so it gets its own test (D-3). Trust class: codebase.
- **Evidence:** `yuio/complete.py:1898-1909` (the reader: `zipimport.zipimporter` branch reading `"yuio/_complete/" + script_name`, on-disk branch via `__file__`), callers at `yuio/complete.py:1609,1652,1757,1833` (`.discovery-notes.md:26`), spec [D8](decision-log.md#d8-reuse-the-completions-package-data-reader). R1 CL-4, CL-5, CL-7 (software-architect A2, junior-developer F-B/F-D converged).
- **Rejected alternatives:**
  - A second, independent reader inside `yuio/ext/ai` — rejected because behavior must match the completions reader and duplication would drift (spec [D8](decision-log.md#d8-reuse-the-completions-package-data-reader)).
  - Re-implement on `importlib.resources` instead of factoring the existing logic — rejected because D8 directs factoring the working-and-in-use logic, not re-writing it on a path with no current coverage in this repo.
  - Hardcode `yuio/_complete/` (or `yuio/ext/ai/_data/`) inside the helper — rejected because the helper must serve both callers; it is parameterized on the in-package rel path and keeps the `yuio/` prefix (R1 CL-7).
- **Specialist owner:** software-architect
- **Revisit criterion:** The zip archive layout changes such that `__loader__.archive` + `zipfile` no longer resolves the `yuio/`-prefixed path, or a third reader need appears that the three functions do not serve.
- **Dissent (if any):** None — converged (R1).
- **Driven by rounds:** R1
- **Dependent decisions:** D-3, D-4
- **Referenced in plan:** Implementation Approach (Architecture and Integration Points), Decomposition and Sequencing, Testing Strategy, Definition of Done

### D-3: Characterization test and behavior-preserving delegation for the reader extraction

- **Question:** The zip-read branch being extracted has zero test coverage. How is the extraction made safe against regression?
- **Decision:** The extraction ships with a **characterization test** against `yuio/_pkg_data.py`: build a temp zip, construct a real `zipimport.zipimporter` over it, and assert the read matches the on-disk read. The refactor keeps `complete._read_script` as a **behavior-preserving one-line delegator**, so the `test/completers/` golden outputs keep guarding the on-disk branch unchanged and the four existing callers are untouched.
- **Rationale:** The zip branch is exercised only by real wheel installs, not by the current suite, so lifting it is an unguarded refactor of the one path resolve most depends on. A characterization test that drives a real `zipimporter` (not a mock loader) is the safety net that makes the extraction and the new `extract_tree` verifiable; behavior-preserving delegation means the existing golden tests continue to cover the on-disk branch for free. Trust class: codebase.
- **Evidence:** `.discovery-notes.md:26,44` (the completions zip-read path has no test coverage in `test/test_complete.py`); `yuio/complete.py:1898-1909` (the branch under extraction). R1 CL-6 (junior-developer F-C, software-architect A2 converged).
- **Rejected alternatives:**
  - Extract the reader and rely only on the existing golden completion tests — rejected because those tests exercise only the on-disk branch (`.discovery-notes.md:26`), so the zip branch and the new `extract_tree` would ship unverified.
  - Rewrite `complete.py`'s four callers onto the new API in the same change — rejected because it churns the golden-output tests and widens the blast radius with no benefit; one-line delegation keeps them untouched.
- **Specialist owner:** junior-developer
- **Revisit criterion:** The completions module migrates off `_read_script`, or `extract_tree` grows a branch the characterization test does not cover.
- **Dissent (if any):** None — converged (R1).
- **Driven by rounds:** R1
- **Dependent decisions:** —
- **Referenced in plan:** Decomposition and Sequencing, Testing Strategy, Definition of Done

### D-4: Atomic version-keyed materialization with no lock and distinct failure modes

- **Question:** When no real on-disk path to the bundle exists (a zip/wheel install), how does `resolve` produce a stable, readable location without ever exposing a partially-prepared one, and how are its failure modes distinguished?
- **Decision:** `resolve_guidance()` in `_resolve.py`, layered above `yuio/_pkg_data.py`, returns the real on-disk path directly for source and editable/development installs ([F12](team-findings.md#f12-editabledevelopment-installs-read-as-an-unhandled-third-case)). Otherwise it materializes the bundle once per `yuio.__version__` into a stable version-keyed directory under the system temp root (the `vhs.default_cache_path` pattern) by building into a **sibling temp directory on the same filesystem** and publishing with a single atomic `os.replace` — so no partial state is ever observable across an interrupted, cleared, or simultaneous preparation, with **no lock**. It never returns a location it has not confirmed points at a readable index. "Guidance unavailable" (too-old yuio or missing/broken index) and "cannot prepare location" (unwritable target) are **distinct failure conditions**; the implementation may realize them as two `AppError` subtypes or one type with distinct messages — the behavioral requirement is distinguishability.
- **Rationale:** T1 fixes the mechanic (real-path-or-materialize, keyed to version, no partial state); this decision honors it with no contradiction. Atomic `os.replace` from a same-filesystem sibling makes "no partial state" a property of the publish step rather than of a lock, which is why the concurrent-writer lock is deferred (see Deferred (YAGNI)). Verifying the index before returning realizes [F7](team-findings.md#f7-a-present-but-broken-guidance-index-had-no-defined-behavior)/[D11](decision-log.md#d11-resolve-returns-the-guidance-index); keeping prepare-failure distinct from guidance-unavailable realizes [F8](team-findings.md#f8-resolve-had-no-defined-behavior-when-it-cannot-prepare-the-location). Trust classes: codebase (`yuio/__version__`, the reader), plus the version-keyed-temp pattern from an external project (provided: `vhs.default_cache_path`).
- **Evidence:** [T1](feature-technical-notes.md#t1-version-keyed-guidance-materialization) (materialize-then-atomically-move; version key; no-partial-state), spec [D3](decision-log.md#d3-version-keyed-materialization-for-packaged-installs), [F8](team-findings.md#f8-resolve-had-no-defined-behavior-when-it-cannot-prepare-the-location), [F9](team-findings.md#f9-the-concurrent-resolve-edge-was-framed-by-mechanic-not-behavior-and-missed-interruption), [F12](team-findings.md#f12-editabledevelopment-installs-read-as-an-unhandled-third-case); `yuio/__init__.py:31-37` + `yuio/_version.py` for the version key (`.discovery-notes.md:28`); `vhs.default_cache_path` (`~/p/python-vhs/vhs/__init__.py`, cited in T1). R1 CL-8 (software-architect A3).
- **Rejected alternatives:**
  - A file lock / lockfile guarding concurrent preparation — rejected because atomic `os.replace` already satisfies F9's no-partial-state guarantee; deferred to the YAGNI ledger until a measured concurrent-corruption failure that atomic rename does not cover.
  - Write the bundle in place at the stable path (no sibling + rename) — rejected because an interrupted or simultaneous write exposes a half-written location, violating [F9](team-findings.md#f9-the-concurrent-resolve-edge-was-framed-by-mechanic-not-behavior-and-missed-interruption)/T1.
  - A fresh throwaway location on every call — rejected by spec [D3](decision-log.md#d3-version-keyed-materialization-for-packaged-installs) (evictable mid-task; re-does the work each call).
  - One undifferentiated failure for both guidance-unavailable and cannot-prepare — rejected because [F7](team-findings.md#f7-a-present-but-broken-guidance-index-had-no-defined-behavior)/[F8](team-findings.md#f8-resolve-had-no-defined-behavior-when-it-cannot-prepare-the-location) require the assistant to tell them apart.
- **Specialist owner:** software-architect
- **Revisit criterion:** A measured concurrent-corruption or partial-state failure that atomic rename does not cover, or a named environment that cannot host the cache under the system temp root (see Deferred (YAGNI): cache-path override).
- **Dissent (if any):** None — converged (R1).
- **Driven by rounds:** R1
- **Dependent decisions:** —
- **Referenced in plan:** Implementation Approach (Runtime Behavior; Data Model and Persistence), Decomposition and Sequencing, RAID Log, Security Posture, Specialist Handoffs for Implementation, Deferred (YAGNI), Definition of Done

### D-5: Fix the bundle read path; defer the production method (X/Y)

- **Question:** This delivery feature must know where in the package to read the bundle from, but the content feature owns *producing* it and its distribution home is deferred (OI-1). What does the plan fix, and what stays deferred?
- **Decision:** Fix only the **read path** at `yuio/ext/ai/_data/`; the reader, materialization, CLI, and check stay agnostic to how the content was produced. The content feature retains ownership of *producing* the bundle, with two live production sub-options that carry **different packaging consequences**: **(X)** reuse the human-readable docs — the package build runs Sphinx and writes output into `_data/`, which is generated and **not** git-tracked, so setuptools_scm's git finder will not include it and packaging needs explicit wheel inclusion of the generated dir (or a generate-and-commit step like `scripts/update_dist`); **(Y)** author in-place — `.md` committed into `_data/`, git-tracked, riding the existing file finder (D-9's assumption). The plan does **not** pick X or Y; it records both and their packaging consequences.
- **Rationale:** The user chose to keep the distribution home deferred (OI-1) rather than have this feature fix it. Fixing the read path is sufficient to build the whole feature except the final wheel-inclusion wiring and resolve's live read of real content, and it does not reopen the content feature's deferred OI-1. Making the reader production-method-agnostic means neither X nor Y changes any code in this package — only the packaging step differs. Trust classes: provided (user input on OQ-1), codebase (setuptools_scm finder convention).
- **Evidence:** User input on OQ-1 (R1: keep the distribution home deferred; fix the read path; X/Y sub-options named). Cross-plan seam R1 CL-12 (junior-developer). `pyproject.toml:75` (no `[tool.setuptools]`; setuptools_scm git finder), `yuio/_complete/` + `scripts/update_dist` generate-and-commit precedent (`.discovery-notes.md:29,31`). Paired content plan defers the distribution home ([../../yuio-agent-skill/feature-implementation-plan.md](../../yuio-agent-skill/feature-implementation-plan.md), OI-1).
- **Rejected alternatives:**
  - Fix the distribution home now in this delivery plan (place and git-track the bundle) — rejected because the user kept OI-1 deferred and it is the content feature's ownership; doing it here would reopen that feature's deferred item.
  - Pick X or Y now — rejected because the choice is the content feature's to make and both are live; committing prematurely would couple this plan to a production method the content feature has not chosen.
- **Specialist owner:** software-architect (read path) / content feature (production method)
- **Revisit criterion:** The content feature chooses X or Y, or fixes the distribution home — at which point the wheel-inclusion wiring (Decomposition unit 5) is finalized.
- **Dissent (if any):** None.
- **Driven by rounds:** R1
- **Dependent decisions:** D-9
- **Referenced in plan:** Context, Implementation Approach (Architecture and Integration Points; External Interfaces), Decomposition and Sequencing, RAID Log, Open Items, Definition of Done

### D-6: Non-interactive handling: detect-and-message for install, target-required for check

- **Question:** `install` prompts for the target when no flag is given, and `check` must run in CI. How is a non-interactive context detected, and what happens when the target is missing there?
- **Decision:** Detect non-interactivity through a **public** signal — `yuio.term.get_tty()` (or catch `UserIoError`) — not the private `_can_query_user`. `install` **detects and messages**: with no target flag and no TTY it stops with a clear "target required in this context" message and writes nothing; with a TTY it prompts. `check` **requires the target** and never prompts: missing target stops with a clear message. No `default_non_interactive` is supplied, because there is no sensible default install/check target.
- **Rationale:** `yuio.io`'s `ask()` raises `UserIoError` in a non-interactive environment when no default is given (`yuio/io.py:1522-1528`); relying on that raw exception would surface an unclear error, so install detects the condition up front and emits the spec's "target required" message ([D5](decision-log.md#d5-install-target-by-flag-or-prompt)/[F5](team-findings.md#f5-install-had-no-defined-behavior-when-it-must-prompt-but-cannot)). `check` never prompts because it is built for CI ([D6](decision-log.md#d6-check-verifies-the-pointer-and-that-guidance-resolves)/[F6](team-findings.md#f6-checks-target-acquisition-was-undefined-for-its-own-ci-use-case)). Using the public `get_tty()` keeps the module off a private API. Passing a non-interactive default is wrong here — there is no correct directory to default to. Trust class: codebase.
- **Evidence:** `yuio/io.py:1520` (`get_tty()`), `yuio/io.py:1522-1528` (non-interactive `UserIoError` unless a default is supplied); `.discovery-notes.md:27`. Spec [D5](decision-log.md#d5-install-target-by-flag-or-prompt)/[F5](team-findings.md#f5-install-had-no-defined-behavior-when-it-must-prompt-but-cannot), [D6](decision-log.md#d6-check-verifies-the-pointer-and-that-guidance-resolves)/[F6](team-findings.md#f6-checks-target-acquisition-was-undefined-for-its-own-ci-use-case). R1 CL-11 (junior-developer OQ-3, software-architect A1 converged).
- **Rejected alternatives:**
  - Detect via the private `_can_query_user` — rejected because it is a private API; the public `get_tty()` (or catching `UserIoError`) conveys the same signal without coupling to internals (`.discovery-notes.md:27`).
  - Supply a `default_non_interactive` target so the prompt silently resolves — rejected because there is no sensible default install/check directory, and a silent default would write the skill somewhere the developer did not choose, contradicting [D5](decision-log.md#d5-install-target-by-flag-or-prompt).
- **Specialist owner:** junior-developer
- **Revisit criterion:** `yuio.io` exposes a first-class "is-interactive" predicate, or a defensible default target emerges (e.g., a single canonical skill directory across tools).
- **Dissent (if any):** None — converged (R1).
- **Driven by rounds:** R1
- **Dependent decisions:** —
- **Referenced in plan:** Implementation Approach (Runtime Behavior), Decomposition and Sequencing, Definition of Done
