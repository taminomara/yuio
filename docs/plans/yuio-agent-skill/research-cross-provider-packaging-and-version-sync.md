# Research: Packaging a yuio AI skill for cross-provider use and version-sync

*Open-ended question: how should yuio package an AI "skill" (instructions that teach an AI coding assistant how to use the library) so it works across AI providers (Claude, Gemini, ChatGPT/Codex, Cursor, and others) and stays in sync with the exact version of yuio a consuming project has installed?*

*Evidence mode: strict (evidence required; every claim is labeled by source and evidence status).*

## Summary

Write the skill once, using the **Agent Skills open standard**: a `SKILL.md` file in a small folder. That single content format is now read by Claude, OpenAI Codex/ChatGPT, GitHub Copilot, Cursor, and Windsurf/Devin.

To tie the skill to a project's installed yuio version, the strongest fit is to ship it **inside yuio itself**. The bundled copy then updates automatically whenever yuio is upgraded, giving the exact-version match you asked for. A small yuio command places (or links) that copy into each tool's skill folder in the consuming project.

The main alternative is a separate PyPI package pinned to a yuio version range. This was weighed and is reasonable if you want the skill's releases to move independently of yuio. It is not recommended here: you asked for the skill to track yuio's exact version, and shipping inside yuio gives that directly, without a second package to release in lockstep.

Two honesty notes from adversarial validation shape the plan.

First, a copied file only "stays in sync" through a deliberate step: a re-run of the command, or reading straight from the package. That is because Python cannot run code automatically when a wheel is installed.

Second, reusing yuio's shell-completion machinery is a **pattern to follow, not code to lift**. The skill is several files, and yuio's current reader handles only one, so this is real new work, not a trivial add-on.

yuio's own plan already decided to defer an automated currency pipeline and to put source-pointers in the skill so its facts self-correct. This lets the packaging-layer sync stay simple for now.

- **Confidence:** Medium

## Research Results

**One content format now reaches almost every named provider: the Agent Skills `SKILL.md`.** A skill is a folder with a `SKILL.md` file whose header carries a `name` and `description`, plus optional `references/`, `scripts/`, and `assets/` subfolders (A1). Anthropic published this as an open standard in December 2025 (A9). Five vendors' own docs now implement the identical format: Claude Code (A3), OpenAI Codex/ChatGPT (A25), GitHub Copilot (A17), Cursor (A15), and Windsurf/Devin (A20). Anthropic's own guidance says this content type, "explaining how to use a tool or follow procedures," is exactly what a Skill is for (A10). So for "teach an assistant how to use my library," `SKILL.md` is the closest thing to a write-once artifact that exists today.

**The catch is that each tool looks for the skill in a different folder.** The content format is shared, but the discovery path is not: `.claude/skills/` (A3), `.codex/skills/` or `.agents/skills/` (A25), `.cursor/skills/` (A15), `.github/skills/` (A17), and `.windsurf/skills/` or `.agents/skills/` (A20). `.agents/skills/` is becoming a shared convention among several tools but is not universal. A single file therefore is not enough on its own: it has to be placed (or symlinked) into the right per-tool directory.

**`AGENTS.md` is broader but does not fit this job, and it misses Claude.** `AGENTS.md` is schema-less Markdown, "a README for agents," adopted by 60,000+ projects and governed by the Linux Foundation alongside MCP (A2, A12, A13). But it is designed for whole-repository build/convention notes, loaded into every session with no triggering or scoping (A2 versus A1). This matters most for this question: **Claude Code does not read `AGENTS.md` natively**. Anthropic's own docs say Claude Code reads `CLAUDE.md`, not `AGENTS.md`, and recommend an import or symlink workaround (A5). The feature request to change this is open with no fix shipped (A6, A7). Relying on `AGENTS.md` alone would fail one of the providers you named. (GitHub Copilot, by contrast, will read a root `CLAUDE.md` or `GEMINI.md` as a fallback, one of the few real cross-reading behaviors (A16).)

**MCP is the wrong tool for static "how to use it" instructions.** The Model Context Protocol is genuinely cross-provider (A12, A13, A24). But its own spec makes its "prompts" a user-invoked, slash-command primitive, not background priming the model loads automatically (A23). Anthropic frames it plainly: MCP connects an assistant to live data and actions; Skills teach it what to do (A10). MCP earns its keep only if yuio also needs to expose live data or actions at runtime (not the case for instructional content), and it costs far more to build and host than a Markdown file.

**Version-sync has one hard constraint: Python cannot run code when a wheel is installed.** There is no supported post-install hook for wheels: the build and the install happen on different machines, so `pip install`/`uv add` cannot call back into the package (A45, A46). Every "keep it synced" mechanism must therefore be an **explicit command** the developer runs (by hand, in a Makefile, in a pre-commit hook, or in CI), never something automatic on install. Even ecosystems that *can* auto-run on install are moving away from it for the same reliability reasons (A42).

**The corroborated pattern for keeping a copied file current is: stamp the version, provide an update command, and offer a `--check` mode that fails on drift.** Three independent ecosystems converge on this shape. `pre-commit` pins an immutable `rev` that only changes via an explicit `autoupdate` (A30). `cruft` records the source version in a sidecar file and `cruft check` exits non-zero in CI when the copy is stale (A32). Generated-code tools stamp the generating tool's version into a "DO NOT EDIT" header: `protoc-gen-go` writes `// versions: // protoc-gen-go v1.27.1` (A41). Type stubs take a related route: encode the runtime version in the stub's own version and declare it as a dependency, though this still needs external bots to bump it (A36, A37).

**A zero-drift alternative exists, reading the skill straight from the installed package, but it is more fragile.** If the copy is a symlink into the installed package (or read from it at runtime), it always matches the installed version by construction, with nothing to check. Claude Code's docs say it follows a symlinked skill directory (A3). Sphinx themes are consumed directly from `site-packages` with no copy at all (A43). And argcomplete's global mode recomputes completions live rather than persisting a file (A39). The costs are real. Symlinks are fragile on Windows and in some CI checkouts. The target is a virtualenv-specific path that cannot be committed. `importlib.resources` warns that a package's files may not exist as real filesystem paths at all, for zip installs (A27). And a teammate who never runs the install command sees nothing in the repo.

This is a genuine trade-off, surfaced here rather than resolved silently. A **committed, version-stamped copy** is visible in `git diff` and works for every tool but can drift, so it needs the `--check` gate. A **symlink/read-from-package** copy never drifts but is fragile and invisible to teammates who did not run the command.

**yuio provides a proven precedent for this, its shell-completion system, but it is a pattern to copy, not code to reuse directly.** yuio ships committed script templates in `yuio/_complete/` carrying a literal `@version@` placeholder: the zsh, fish, and PowerShell templates carry it, but the bash template does not (A49). At runtime, `yuio.complete._read_script` reads a template out of the installed wheel, handling both zip-imported and source installs, and `_write_script` substitutes `yuio.__version__` into it (A50). The built-in `--completions` option triggers this and writes the finished scripts into the user's environment (A51, A52). yuio's version is available at runtime as `yuio.__version__`, from setuptools-scm via `yuio/_version.py` (A47, A48).

Validation found two limits to this reuse. First, the reader reads exactly **one named file** and does no directory walking (A50). An Agent Skills bundle, by contrast, is a folder: `SKILL.md` plus a `references/` tree, and the team's own plan commits to one skill with roughly 53 reference scopes (A56, A1). Second, yuio's own test suite has **no test** exercising the zip-read path. So copying a whole skill folder out of an installed wheel is new code, more naturally built on `importlib.resources.files()` (A27, A28) than on yuio's single-file `zipfile` branch.

yuio also has other pieces that could help. It has a "generate an artifact and commit it before release" flow, `scripts/update_dist` (A53), and in-tree Markdown/reStructuredText parsers (`yuio.md`, `yuio.rst`, `yuio.doc`) that could render a skill in the terminal (A55).

What yuio does **not** have is a unified generated-file marker. `scripts/check_file_headers` enforces one copyright preamble on `.py` files and skips known-generated paths by hardcoded glob, so each generated artifact carries its own ad hoc "generated" notice (A54). A new skill folder would need the pre-commit config extended by hand.

**One thing yuio does not have yet: a command of its own to run.** yuio is a library with no `[project.scripts]` console-script entry point: the `--completions` option lives on the CLIs that people *build with* yuio, not on yuio itself (A47, A51). Installing a skill into a consuming project needs a yuio-level command, which is a genuinely new surface. This could be either a console-script or a `python -m yuio install-skill` entry (a `__main__.py`). The latter option keeps yuio's "library, not a CLI tool" posture.

**Bundling a new folder into the wheel works by default, with one silent precondition: the files must be tracked in git.** yuio's build has no `package_data` or `MANIFEST.in` config; inclusion is handled by setuptools-scm's git-based file finder (A47). Validation confirmed this empirically by building the wheel: an untracked `yuio/_skill/` folder is **omitted with no error**, and the same folder staged in git is included. Any build-time-generated or `.gitignore`d skill folder would silently vanish from the wheel: a quiet failure to guard against, not a loud one.

**A version-stamped copy only truly "stays in sync" if the check is wired into CI, and the project already deferred that on purpose.** A `--check` mode that compares the copy against the installed yuio is inert until something runs it. The install command provides the primitive but does not install the CI/pre-commit wiring; that step comes later.

Separately, yuio's own plan already treats an automated currency pipeline as premature. Open item OI-2 defers it until the skill "demonstrably drifts from yuio across a release." The plan already designs a cheaper, content-level mitigation instead: decision D4, "defer to yuio source as authority," puts source-pointers on load-bearing facts so mismatches self-correct rather than sit silently (A56). The packaging-layer sync should therefore stay minimal now and lean on D4, not race ahead of the project's own decision.

**This research resolves two questions the team already parked.** An in-repo plan for a "yuio Agent Skill" exists (`docs/plans/yuio-agent-skill/`, `SKILLS_PLAN.md`). It already decided to target the current API and defer to yuio's source as the authority. It leaves two open items: where the skill is distributed (OI-1) and how it stays current (OI-2) (A56). The recommendation below is a direct answer to those two open items.

**Two conflicts and one negative result, surfaced rather than hidden.**

- The two web angles weighed delivery differently: one leaned toward a symlink/read-from-package default, the other toward a committed copy with a check gate. These are not contradictory; they are the two sides of the trade-off above. The recommendation picks the committed-copy default because it matches yuio's own committed-artifact convention (A49, A54), while offering the symlink as an option.
- Secondary sources disagreed on whether some tools (e.g. Cline) already read `AGENTS.md`. The tools' own current docs (A21) are treated as authoritative over blog claims.
- **No example was found of a PyPI library that already ships and version-syncs an AI skill.** The approach composes well-established patterns, but yuio would be doing something close to novel, so a few specifics need a real-world check, not documentation alone.

## Options to Consider

Each option is an end-to-end strategy covering both axes the question asks about: which format reaches the providers, and how the copy stays synced to the installed yuio version.

### O1: Bundle a `SKILL.md` in the yuio wheel; install it with an explicit, version-stamped yuio command that has a `--check` drift mode

- **What it is:** Author the skill as an Agent Skills `SKILL.md` folder and ship it inside the package (a new `yuio/_skill/` directory that the wheel includes automatically, as long as the files are tracked in git). A new yuio command (`python -m yuio install-skill`, or a console-script) reads the bundled skill out of the installed wheel. It stamps the skill with `yuio.__version__` and writes a copy into the consuming project's chosen skill directory, or several, for multiple tools. A `--check` mode compares the stamped copy against the installed yuio version and exits non-zero on mismatch, for CI or pre-commit. Optionally emit a thin `AGENTS.md` pointer alongside for tools that do not read Agent Skills.
- **Trade-offs:** The bundled copy is *always* the exact version of the installed yuio. The committed copy is visible in `git diff` the moment yuio is upgraded and the check re-runs. It works for every tool that reads a real file, not only symlink-followers. yuio's completion system is a working **precedent** for the read-from-wheel + version-stamp shape (A49, A50, A51), which de-risks the design. Costs, sharpened by validation, cut the other way. The reuse is a pattern, not a lift: copying a *folder* (not a single file) out of a wheel is new code on `importlib.resources` (A27), and the analogous zip-read path is untested in yuio today (A50). It needs one new yuio-level command (A47). The `--check` gate is inert until wired into CI/pre-commit, so "stays in sync" is conditional on that downstream step (A45, A46). And the bundled files must be git-tracked, or they silently drop from the wheel (A47).
- **Rests on:** A1, A3, A10, A15, A17, A25 (format); A27, A28, A29, A45, A46 (bundling and the no-post-install-hook constraint); A30, A32, A41 (stamp + update + check pattern); A47, A48, A49, A50, A51, A52, A53 (yuio's precedent and current state).
- **Evidence status:** corroborated for every load-bearing part; the new command and the directory-copy primitive are design/implementation work, not evidence gaps.

### O2: Same bundle, but install as a symlink / read straight from the package: zero drift, no check needed

- **What it is:** The install command creates a symlink from the consuming project's skill directory to the skill inside the installed package, or the skill is consumed in place. Either way, there is only ever one copy, and it always matches the installed yuio version.
- **Trade-offs:** Drift is impossible by construction: no `--check` needed. The general "read installed assets in place" pattern is well precedented in Python (Sphinx themes, A43; argcomplete's live recompute, A39). But the analogy is weaker than it looks. Sphinx's *own* process reads its theme, whereas here an external, closed-source AI tool must follow a symlink into the consuming project's repo, a behavior yuio cannot see or control. The docs support this only for Claude Code, on a single vendor source (A3). Further costs apply. Symlinks are fragile on Windows and in some CI flows. The link target is a virtualenv-specific path that cannot be committed, so it must be recreated per environment; this gives back much of O1's "must re-run" cost without O1's committed-in-repo visibility. `importlib.resources` warns the package's files may not have a stable real path for zip installs (A27). And a teammate who never runs the command sees nothing in the repo.
- **Rests on:** A3, A27, A39, A43.
- **Evidence status:** corroborated for the general "read-from-package" pattern; single-source (caveated) for the specific claim that Claude Code follows a symlinked skill directory. Verify in practice before relying on it.

### O3: Ship a single `AGENTS.md` (or `CLAUDE.md`) only

- **What it is:** Put one Markdown instructions file at the repo root and rely on broad `AGENTS.md` adoption; version-sync it with the same explicit command as O1.
- **Trade-offs:** Lowest effort and broadest nominal adoption (A2, A12), and Copilot's fallback reading of `CLAUDE.md`/`GEMINI.md` adds reach (A16). But `AGENTS.md` is whole-repo README content, not triggered/scoped library guidance (A1 versus A2), and **Claude Code does not read it natively** (A5, A6, A7), failing a named provider. It does not solve version-sync on its own; it still needs O1's command.
- **Rests on:** A2, A5, A6, A7, A12, A16.
- **Evidence status:** adoption corroborated; the Claude Code gap corroborated by three independent Anthropic-side artifacts.

### O4: Canonical source plus a third-party generator (rulesync-style) that emits per-tool files

- **What it is:** Keep one canonical source and run a generator tool to produce `SKILL.md`, `AGENTS.md`, and per-tool files for many assistants.
- **Trade-offs:** Directly targets the "different folder per tool" and fast-churn problems by regenerating outputs from one input (A22). But it adds a third-party build dependency; rulesync is young and single-maintainer-scale with no independent audit found, so its correctness on edge cases is unverified (A22). For yuio specifically, this is redundant with yuio's own ability to render and generate artifacts: yuio can emit its own small per-tool set without taking the dependency.
- **Rests on:** A22 (single-source for the tool's completeness); A2.
- **Evidence status:** the pattern is sound; the specific tool is single-source. Evaluate directly, do not adopt on this brief's word.

### O5: An MCP server exposing library usage guidance

- **What it is:** Serve the guidance through a Model Context Protocol server.
- **Trade-offs:** Cross-provider at the protocol level (A12, A13), and the right choice if yuio needs to expose live data/actions. But it is not the right choice for static "how to use it" content, per MCP's own spec and Anthropic's own guidance (A10, A23), and it is far heavier to build, host, and maintain than a Markdown file.
- **Rests on:** A10, A12, A13, A23.
- **Evidence status:** the "wrong tool for static instructions" conclusion is corroborated by two independent kinds of evidence.

### O6: Ship the skill as a separate PyPI package pinned to a yuio version range

- **What it is:** Publish the skill content as its own distribution (e.g. `yuio-skill`) whose metadata pins a compatible yuio range (`yuio>=X.Y,<X.(Y+1)`). A consuming project adds it as a dev dependency, and the **package resolver** (not a developer-run command) keeps the two compatible. This is the same mechanism PEP 561 type-stub packages use to track their runtime package (A36, A37). A thin command or `SKILL.md` entry point still places the files into each tool's skill directory.
- **Trade-offs:** This is the option that most directly closes O1's admitted weakness: it makes "compatible with the installed yuio" a resolver constraint rather than a diligence task, with no CI wiring required. But three costs pull against it for *this* requirement. The pin is a **range, not an exact version**, so it guarantees compatibility, not the exact-version match the question asks for. The resolver still only *bumps* on a lockfile update, which in practice needs a bot like Dependabot/Renovate (A37). And it is a **second package to release in lockstep** with yuio, since every release needs a matching or range-compatible skill release, doubling the publishing surface. It also cuts against yuio's minimal-footprint posture only indirectly (it is opt-in, not a runtime dep). This option was named in yuio's own plan as the "standalone package" arm of OI-1 (A56).
- **Rests on:** A36, A37 (resolver-based version tracking); A29 (entry point for file placement); A56 (named in yuio's own plan).
- **Evidence status:** corroborated. The resolver-pin pattern rests on PEP 561 (primary) plus community practice (A37), and the option is named in the project's own authoritative planning source.

## Recommendation

- **Recommendation:** **O1**. Author the skill as an Agent Skills `SKILL.md` folder, ship it inside yuio, and install it into a consuming project with an explicit yuio command. Emit a thin **`AGENTS.md`** pointer alongside (from O3) at near-zero cost, so tools that do not read Agent Skills still get coverage. Offer **O2 (symlink / read-from-package)** as an optional zero-drift mode where the platform and target tool support it. Keep the currency machinery minimal for now: a version stamp plus an optional `--check` mode, leaning on the project's already-decided content-level mitigation (source-pointers, D4) rather than building an automated pipeline the project explicitly deferred (OI-2). This matches the question's better-supported reading: one canonical source producing a small per-tool set, rather than "one file works everywhere."
- **The one decision that flips O1 vs O6:** whether the skill's releases should be coupled to yuio's. If you want the skill to track yuio's **exact** installed version and avoid a second package, ship inside yuio (O1). If you would rather the skill move on its own cadence and let the resolver enforce a compatible *range*, ship a pinned companion package (O6). The question as asked ("stays in sync with yuio's version", "keep it up-to-date with yuio's version") points to exact-version coupling, so O1 is recommended. But O6 is the right call if a decoupled release cadence turns out to matter, and it closes O1's "someone must re-run or wire CI" gap by construction. This is a genuine either/or the team should decide before implementation; it is not a settled winner on every axis.
- **Evidence basis:**
  - *Format (corroborated):* `SKILL.md` is the portable content standard for procedural "how to use this library" guidance. Five independent vendor docs implement the identical format (A1, A3, A15, A17, A25), and Anthropic's own comparison says this content type is what Skills, not MCP or `AGENTS.md`, are for (A10, cross-checked against A23).
  - *Version-sync (corroborated):* The sync must be an explicit action, because Python wheels have no post-install hook (A45, A46). The stamp-plus-update-plus-`--check` shape is corroborated across three independent ecosystems (A30, A32, A41). One validation caveat carries into the recommendation: `--check` only enforces sync once wired into CI/pre-commit, which is downstream of O1 itself.
  - *Fit to yuio (corroborated, codebase, authoritative on current state):* yuio's completion-script flow is a working **precedent** for the read-from-wheel + version-stamp shape (A49, A50, A51), with a runtime version source (A48) and a generate-and-commit precedent (A53) already present. Validation sharpened the fit: the reuse is a pattern, not a code lift. A multi-file skill folder needs a new directory-copy primitive on `importlib.resources` (A27), and yuio has no unified generated-file marker to reuse (A54). So O1 is de-risked but not free.
  - *Single-source, carried with caveats (not sole basis for the recommendation):* Claude Code following a symlinked skill directory (A3): verify before relying, and O1 works without it. Also the choice of any specific generator tool for O4 (A22): evaluate directly.
  - *Explicitly not recommended:* MCP (O5) for static instructional content, on corroborated evidence (A10, A23).

## Validation

An adversarial validator attacked the evidence, the options framing, the recommendation, and the integrity of the evidence-gathering. It verified every codebase citation against the tree and **built the wheel twice** to test the packaging assumption empirically. The recommendation survives, with two factual corrections and one material option added (both applied above).

### V1: yuio has a reusable generated-vs-hand-edited marker convention

- **Strategy:** Challenge the Evidence
- **Investigation:** Read `scripts/check_file_headers` and `.pre-commit-config.yaml`. The enforced preamble is a *copyright* notice on `.py` files; the hook is scoped to Python and excludes known-generated paths (`yuio/_dist/*`, `yuio/_version.py`) by hardcoded glob. Generated artifacts each carry their own ad hoc "generated" text.
- **Result:** Refuted.
- **Impact:** A54 was overstated. Corrected in Research Results and in the Sources entry; a new skill folder would need the pre-commit config extended by hand. Does not break O1; weakens the "everything already exists" signal.

### V2: all four completion templates carry the `@version@` stamp

- **Strategy:** Challenge the Evidence
- **Investigation:** `grep "@version@" yuio/_complete/complete.bash` → no match; the zsh, fish, and PowerShell templates do carry it.
- **Result:** Partially Refuted (3 of 4).
- **Impact:** A49 corrected to note bash is un-stamped. Minor, but the "uniform working template" claim was not uniform.

### V3: a new `yuio/_skill/` folder is included in the wheel automatically

- **Strategy:** Challenge the Evidence (edge case)
- **Investigation:** Built the wheel with an untracked test folder (absent from wheel, no error) and again with it git-staged (present). Inclusion is setuptools-scm's git file finder, not plain auto-discovery.
- **Result:** Confirmed, with an unstated precondition: files must be git-tracked.
- **Impact:** Supports O1's packaging assumption. Added the git-tracked precondition explicitly, since the failure mode is silent.

### V4: the options set is complete

- **Strategy:** Challenge the Options Framing
- **Investigation:** No option covered a separate PyPI package pinned to a yuio range. Yet the report's own authoritative source (feature-specification OI-1, A56) names "co-located vs standalone package" as the binary, and the report claims to answer that open item. The standalone arm closes O1's admitted weakness the way PEP 561 stubs do (A36, A37, already in the registry).
- **Result:** Refuted (a real, self-cited option was missing).
- **Impact:** Material. Added as **O6** and folded into the Recommendation as the explicit either/or that hinges on release-cadence coupling.

### V5: O1 reuses yuio's completion machinery "almost verbatim"

- **Strategy:** Challenge the Recommendation
- **Investigation:** `yuio/complete.py:1898-1909` reads exactly one named entry with no directory walking; the planned skill is multi-file (`SKILL.md` + ~53 reference scopes per the decision log). The zip-read path has no test coverage in yuio's suite.
- **Result:** Partially Refuted.
- **Impact:** The "one small command" framing understated the lift. Recommendation now says the reuse is a pattern, not a code lift, and points to `importlib.resources` for the new directory-copy primitive.

### V6: discounting Anthropic-originated sources changes the recommendation

- **Strategy:** Challenge the Evidence-Gathering Integrity
- **Investigation:** Anthropic is concentrated across the standard's origin (A9), the Skills-vs-MCP rule (A10), and the Claude Code `AGENTS.md` gap (A5–A7). Sensitivity test: discounting the symlink claim (A3) or the adoption counts (A2, A26) does not move O1. The format argument rests on five independent vendor docs, and O1 uses committed copies, not symlinks. The MCP-rejection rule (A10) is independently backed by MCP's own AAIF-governed spec (A23).
- **Result:** Partially Refuted (caveat real, non-fatal).
- **Impact:** No change to O1. Noted in Remaining Risks that the MCP-rejection framing ultimately traces to a distinction Anthropic invented, though a second source corroborates it.

### V7: the ~46 web sources can be independently re-verified in this pass

- **Strategy:** Challenge the Evidence-Gathering Integrity
- **Investigation:** The validator had no web-fetch tool and the sources postdate the model's training cutoff, so it could not re-fetch or cross-check them from prior knowledge.
- **Result:** Confirmed as a validation gap (not a refutation).
- **Impact:** Before implementation, the per-tool skill-discovery paths (the literal directories O1's command will write to) should be re-verified with live web access. One wrong path silently breaks that provider.

### V8: building the stamp/command/`--check` machinery now is the right amount of engineering

- **Strategy:** Challenge the Assumptions
- **Investigation:** OI-2 (automated currency) was explicitly deferred as premature (`feature-specification.md`), and decision D4 already designs a content-level drift mitigation (source-pointers). The report engaged with neither.
- **Result:** Partially Refuted.
- **Impact:** Recommendation reframed to keep currency minimal now and lean on D4, consistent with the project's own YAGNI decision, rather than racing to build a pipeline.

### V9: the `--check` gate makes O1 "stay in sync"

- **Strategy:** Challenge the Recommendation
- **Investigation:** A `--check` mode is inert until wired into CI/pre-commit, which O1 provides the primitive for but does not itself install.
- **Result:** Confirmed (completeness gap).
- **Impact:** Recommendation now states the conditionality plainly and points to O6 as the option that closes the loop without CI wiring.

### V10: the Sphinx-theme analogy makes O2 sound like established practice

- **Strategy:** Challenge the Evidence
- **Investigation:** Sphinx's own process reads its theme; O2 needs a third-party AI tool to follow a symlink into the consuming repo, a different, less-established claim.
- **Result:** Partially Refuted (minor).
- **Impact:** O2's trade-offs now separate the well-precedented "read in place" pattern from the load-bearing, single-source symlink-following claim.

### Adjustments Made

The recommendation stands (O1), but the draft was changed in four substantive ways.

- **O6 (standalone pinned package) was added** as a first-class option, and the recommendation now frames O1-vs-O6 as the team's real either/or.
- The **"near-verbatim reuse" claim was corrected** to "a pattern, not a code lift," with the multi-file directory-copy work called out.
- **Currency was reframed** to respect the project's YAGNI defer of OI-2 and lean on D4.
- **Two factual errors** (A49 bash stamp, A54 marker convention) were fixed, along with the **git-tracked wheel precondition**.

### Confidence Assessment

- **Confidence:** Medium
- **Remaining Risks:**
  - The ~46 web sources were not independently re-verified in validation (V7), and the per-tool discovery paths need a live recheck before any command hardcodes them.
  - The AI-assistant ecosystem moved twice during the research window: Gemini CLI → Antigravity, and Windsurf → Devin (A19, A20). The landscape snapshot has a weeks-scale shelf life.
  - No PyPI library was found already shipping a version-synced AI skill, so O1 is close to novel, and the directory-copy path is unbuilt and untested even in its single-file precursor (V5).
  - The MCP-rejection framing traces to an Anthropic-invented distinction, corroborated but worth watching (V6).
  - Whether `--check` currency belongs in scope at all is a live question the project already parked (V8, V9).

## Sources

| ID | Source | Link / location | Retrieved | Trust class | Summary (one line) | Evidence status |
|---|---|---|---|---|---|---|
| A1 | Agent Skills Specification | https://agentskills.io/specification | 2026-08-01 | web | `SKILL.md` folder format: `name`/`description` frontmatter + `references/`/`scripts/`/`assets/`; version only as free-form metadata | corroborated by A3, A25 |
| A2 | AGENTS.md canonical site | https://agents.md/ | 2026-08-01 | web | Schema-less "README for agents"; 60k+ projects, 20+ tools; does not position vs SKILL.md | corroborated by A12, A16, A20 |
| A3 | Claude Code — Skills | https://code.claude.com/docs/en/skills | 2026-08-01 | web | Claude Code follows the Agent Skills standard; skills in `.claude/skills/`; follows a symlinked skill dir | corroborated by A1 (format); single-source (symlink behavior) |
| A4 | Claude Platform — Agent Skills overview | https://platform.claude.com/docs/en/agents-and-tools/agent-skills/overview | 2026-08-01 | web | Three-tier progressive disclosure; custom skills do not sync across claude.ai/API/Claude Code | corroborated by A1, A3 |
| A5 | Claude Code — memory docs | https://code.claude.com/docs/en/memory | 2026-08-01 | web | "Claude Code reads CLAUDE.md, not AGENTS.md"; recommends `@AGENTS.md` import or symlink | corroborated by A6, A7 |
| A6 | claude-code issue #34235 | https://github.com/anthropics/claude-code/issues/34235 | 2026-08-01 | web | Open request for native AGENTS.md reading; no maintainer commitment | corroborated by A5, A7 |
| A7 | Claude Code changelog | https://code.claude.com/docs/en/changelog | 2026-08-01 | web | No entry adds AGENTS.md support as of retrieval — confirms gap is current | corroborated by A5, A6 |
| A8 | Simon Willison — Agent Skills | https://simonwillison.net/2025/Dec/19/agent-skills/ | 2026-08-01 | web | Independent confirmation of open standard + growing adoption; flags spec looseness | corroborated by A1, A3; single-source on maturity critique |
| A9 | Anthropic engineering — Agent Skills | https://www.anthropic.com/engineering/equipping-agents-for-the-real-world-with-agent-skills | 2026-08-01 | web | Skills published as open standard for portability; complements MCP | single-source (interested party) on framing; portability corroborated by A1, A3 |
| A10 | Claude blog — Skills vs MCP | https://claude.com/blog/skills-explained | 2026-08-01 | web | "Explaining how to use a tool = a Skill; accessing the tool = MCP" | corroborated by A23 |
| A11 | agentsmd/agents.md repo | https://github.com/agentsmd/agents.md | 2026-08-01 | web | MIT; ~23.3k stars; no comparison to SKILL.md/CLAUDE.md | corroborated by A2 |
| A12 | Linux Foundation — AAIF formation | https://www.linuxfoundation.org/press/linux-foundation-announces-the-formation-of-the-agentic-ai-foundation | 2026-08-01 | web | AAIF (Dec 2025) governs MCP, goose, AGENTS.md; Anthropic a platinum member | corroborated by A2, A13 |
| A13 | OpenAI — AAIF co-founding | https://openai.com/index/agentic-ai-foundation/ | 2026-08-01 | web | OpenAI donated AGENTS.md governance; same facts as A12 | corroborated by A12 |
| A14 | Cursor — Rules | https://cursor.com/docs/rules | 2026-08-01 | web | `.cursor/rules/*.mdc` with frontmatter; AGENTS.md supported as alternative; nested AGENTS.md | single-source (field names) |
| A15 | Cursor — Skills | https://cursor.com/docs/skills | 2026-08-01 | web | Cursor supports Agent Skills; `.cursor/skills/`; matches A1 format | corroborated by A1, A3, A17, A25 |
| A16 | GitHub Copilot — custom instructions | https://docs.github.com/copilot/customizing-copilot/adding-custom-instructions-for-github-copilot | 2026-08-01 | web | Reads `.github/copilot-instructions.md`, AGENTS.md anywhere, and root CLAUDE.md/GEMINI.md as fallback | corroborated by A2; single-source (CLAUDE/GEMINI fallback) |
| A17 | GitHub — Copilot supports Agent Skills | https://github.blog/changelog/2025-12-18-github-copilot-now-supports-agent-skills/ | 2026-08-01 | web | Copilot adopted SKILL.md under `.github/skills/<name>/SKILL.md` (Dec 18 2025) | corroborated by A1, A3, A15, A25 |
| A18 | Gemini CLI — GEMINI.md docs | https://github.com/google-gemini/gemini-cli/blob/main/docs/cli/gemini-md.md | 2026-08-01 | web | Hierarchical `GEMINI.md`; `context.fileName` can be pointed at AGENTS.md but not by default | corroborated by A2 |
| A19 | Google — Gemini CLI → Antigravity | https://developers.googleblog.com/an-important-update-transitioning-gemini-cli-to-antigravity-cli/ | 2026-08-01 | web | Gemini CLI sunset for consumer users June 18 2026; Agent Skills carry forward, no parity guarantee | corroborated by two independent outlets (staleness flag) |
| A20 | Devin/Windsurf — AGENTS.md docs | https://docs.devin.ai/desktop/cascade/agents-md | 2026-08-01 | web | Windsurf → Devin Desktop rebrand; auto-discovers AGENTS.md; skills in `.agents/skills/`/`.windsurf/skills/` | corroborated by A2; rebrand corroborated by 3 outlets |
| A21 | Cline — Rules | https://docs.cline.bot/customization/cline-rules | 2026-08-01 | web | Reads `.clinerules/`, `.cursorrules`, `.windsurfrules`, AGENTS.md ("cross-tool compat") | corroborated by A2; conflicts with older secondary sources (recorded) |
| A22 | rulesync repo | https://github.com/dyoshikawa/rulesync | 2026-08-01 | web | One canonical `.rulesync/` → 40+ targets incl. AGENTS.md and Agent Skills; ~1.3k stars, MIT | single-source (feature completeness) |
| A23 | MCP — Prompts spec | https://modelcontextprotocol.io/specification/2025-11-25/server/prompts | 2026-08-01 | web | MCP "prompts" are user-invoked slash commands, not auto-loaded background instructions | corroborated by A10 |
| A24 | MCP adoption stats | https://www.digitalapplied.com/blog/mcp-adoption-statistics-2026-model-context-protocol | 2026-08-01 | web | ~97M monthly MCP SDK downloads; all major providers support MCP | single-source (figure); qualitative claim corroborated by A12, A13 |
| A25 | ChatGPT/Codex — Build skills | https://learn.chatgpt.com/docs/build-skills | 2026-08-01 | web | Codex/ChatGPT skills build on the Agent Skills standard; `.agents/skills/` discovery; optional `agents/openai.yaml` | corroborated by A1, A3, A17 |
| A26 | Agentman — Agent Skills ecosystem 2026 | https://agentman.ai/blog/agent-skills-ecosystem-report-2026 | 2026-08-01 | web | ~40 products on the agentskills.io showcase (June 2026) | single-source (exact count) |
| A27 | Python — importlib.resources | https://docs.python.org/3/library/importlib.resources.html | 2026-08-01 | web | Read bundled files via `files()`; resources may not be real filesystem paths (zip installs) | corroborated by A28 |
| A28 | setuptools — Data Files | https://setuptools.pypa.io/en/latest/userguide/datafiles.html | 2026-08-01 | web | `package_data`/`include_package_data` to bundle non-code files; use importlib.resources at runtime | corroborated by A27 |
| A29 | PyPA — command-line tools | https://packaging.python.org/en/latest/guides/creating-command-line-tools/ | 2026-08-01 | web | `[project.scripts]` console-script entry point makes `pip install` produce a runnable command | single source (official) |
| A30 | pre-commit | https://pre-commit.com/ | 2026-08-01 | web | Immutable `rev` pin; `autoupdate` changes it explicitly; pinning is deliberate, not automatic | single-source for tool; pattern corroborated by A32, A41 |
| A31 | Copier — Updating | https://copier.readthedocs.io/en/stable/updating/ | 2026-08-01 | web | Records answers + template git tag; `copier update` regenerates, diffs, patches, preserving edits | corroborated by A32 |
| A32 | cruft | https://github.com/cruft/cruft | 2026-08-01 | web | Stores template commit in `.cruft.json`; `cruft check` fails CI when stale — closest `--check` prior art | corroborated by A31, A33 |
| A33 | Cookiecutter issue #784 | https://github.com/cookiecutter/cookiecutter/issues/784 | 2026-08-01 | web | Cookiecutter has no built-in update/sync; community points to Copier/cruft | corroborated by A31, A32 |
| A34 | shadcn/ui CLI | https://ui.shadcn.com/docs/cli | 2026-08-01 | web | `add` copies component source into the project; no post-hoc drift detection | corroborated by A35 |
| A35 | Vercel — What is shadcn/ui | https://vercel.com/i/what-is-shadcn | 2026-08-01 | web | "You own the components"; npm update won't touch copies — intentional | corroborated by A34 |
| A36 | PEP 561 | https://peps.python.org/pep-0561/ | 2026-08-01 | web | Stub packages indicate supported runtime versions via ordinary dependency specifiers | corroborated by A37 |
| A37 | discuss.python.org — stub sync | https://discuss.python.org/t/keeping-type-stub-package-versions-in-sync/57671 | 2026-08-01 | web | Stub version mirrors runtime version; teams rely on Dependabot/Renovate to bump | corroborated by A36 |
| A38 | Click — Shell Completion | https://click.palletsprojects.com/en/stable/shell-completion/ | 2026-08-01 | web | Generates completion script on demand; user saves/sources it; no staleness check | single source |
| A39 | argcomplete | https://kislyuk.github.io/argcomplete/ | 2026-08-01 | web | Global mode recomputes completions live each shell start — no persisted file, zero drift | single source |
| A40 | git submodule vs subtree | https://adam-p.ca/blog/2022/02/git-submodule-subtree/ | 2026-08-01 | web | Submodule = pinned pointer (easy to leave stale); subtree = embedded copy (hard to re-sync) | corroborated by independent write-up |
| A41 | protoc-gen-go header | https://pkg.go.dev/google.golang.org/protobuf/cmd/protoc-gen-go | 2026-08-01 | web | Generated files carry `// Code generated ... DO NOT EDIT` + `// versions:` tool-version stamp | corroborated (same header found verbatim across repos) |
| A42 | husky — no autoinstall | https://blog.typicode.com/posts/husky-git-hooks-autoinstall/ | 2026-08-01 | web | Moved off automatic postinstall to an explicit committed step due to silent failures | corroborates A45/A46 at pattern level |
| A43 | Sphinx — HTML theming | https://www.sphinx-doc.org/en/master/usage/theming.html | 2026-08-01 | web | pip-installed theme read directly from site-packages via `conf.py`; never copied | single source (uncontroversial) |
| A44 | create-react-app — eject | https://create-react-app.dev/docs/available-scripts/ | 2026-08-01 | web | `eject` copies config once, irreversibly; no sync back | corroborated by independent write-ups |
| A45 | pypa/setuptools discussion #4791 | https://github.com/pypa/setuptools/discussions/4791 | 2026-08-01 | web | No supported post-install hook for wheels; install doesn't call back into the package | corroborated by A46 |
| A46 | bugs.python.org issue 36269 | https://bugs.python.org/issue36269 | 2026-08-01 | web | "post install in setup.py does not work through pip" — long-standing confirmation | corroborated by A45 |
| A47 | yuio — pyproject.toml | yuio/pyproject.toml:5,72-76 | n/a | codebase | setuptools + setuptools-scm (dynamic version → `yuio/_version.py`); no `[project.scripts]` | authoritative (current state) |
| A48 | yuio — version at runtime | yuio/__init__.py:31-37, yuio/_version.py | n/a | codebase | `yuio.__version__` / `__version_tuple__` / `__commit_id__` available at runtime | authoritative |
| A49 | yuio — completion templates | yuio/_complete/complete.{bash,zsh,fish,ps1} | n/a | codebase | Committed templates; zsh/fish/ps1 carry `@version@` + "generated by Yuio @version@" marker; bash is un-stamped (corrected in validation, V2) | authoritative |
| A50 | yuio — read/stamp template | yuio/complete.py:1877-1909 | n/a | codebase | `_read_script` reads template from wheel (zip or source); `_write_script` substitutes `yuio.__version__` | authoritative |
| A51 | yuio — --completions option | yuio/cli.py:2038-2120 | n/a | codebase | Built-in `--completions` option triggers script generation/installation (on apps built with yuio) | authoritative |
| A52 | yuio — write into user env | yuio/complete.py:1453-1572 | n/a | codebase | `_write_completions` writes stamped scripts into XDG dirs in the user's environment | authoritative |
| A53 | yuio — generate-and-commit flow | scripts/update_dist, poe_tasks.toml:65-75 | n/a | codebase | Dev task fetches upstream, wraps in version-stamped template, writes committed `yuio/_dist/…` | authoritative |
| A54 | yuio — file-header convention | scripts/check_file_headers:11-19, .pre-commit-config.yaml | n/a | codebase | Enforces one copyright preamble on `.py` files, excludes generated paths by hardcoded glob; NO unified generated-vs-hand-edited marker (corrected in validation, V1) | authoritative |
| A55 | yuio — doc parsers | yuio/doc.py, yuio/md.py, yuio/rst.py | n/a | codebase | In-tree Markdown/reStructuredText/AST parsers usable to render a skill in the terminal | authoritative |
| A56 | yuio — existing skill plan | docs/plans/yuio-agent-skill/feature-specification.md, SKILLS_PLAN.md | n/a | codebase | Existing plan targets current API, defers to yuio source; open items OI-1 (distribution) and OI-2 (currency) | authoritative |

### A1: Agent Skills Specification (recommendation-bearing)

- **Link / location:** https://agentskills.io/specification
- **Retrieved:** 2026-08-01
- **Trust class:** web (outside the trust boundary)
- **Summary:** Defines the `SKILL.md` folder format: required `name` and `description` frontmatter, optional `references/`, `scripts/`, `assets/` subfolders, three-tier progressive-disclosure loading. A version field exists only as author-defined free-form `metadata`, with no drift-detection or upstream-version semantics in the spec itself. This is the portable content format the recommendation is built on.
- **Evidence status:** corroborated by A3, A15, A17, A25 (independent vendor docs implementing the same fields).

### A10: Skills vs MCP (Claude blog, recommendation-bearing)

- **Link / location:** https://claude.com/blog/skills-explained
- **Retrieved:** 2026-08-01
- **Trust class:** web (Anthropic, interested party, cross-checked)
- **Summary:** States the decision rule the recommendation uses to reject MCP for this use case: "If you're explaining how to use a tool or follow procedures, that's a Skill. If you need Claude to access the tool, that's MCP." Cross-checked against MCP's own spec (A23), which independently confirms MCP prompts are user-invoked rather than auto-loaded instructions.
- **Evidence status:** corroborated by A23.

### A45 / A46: No post-install hook for wheels (recommendation-bearing)

- **Link / location:** https://github.com/pypa/setuptools/discussions/4791 ; https://bugs.python.org/issue36269
- **Retrieved:** 2026-08-01
- **Trust class:** web
- **Summary:** Two independent sources confirm Python wheels have no supported post-install hook: the build and install steps are decoupled, so `pip install` cannot run package code. This is why the recommendation's version-sync must be an explicit command rather than automatic on install.
- **Evidence status:** mutually corroborated (A45 ↔ A46), and reinforced at the pattern level by A42 (husky moving off autoinstall).

### A49 / A50 / A51: yuio's completion-script mechanism (recommendation-bearing, codebase anchor)

- **Link / location:** yuio/_complete/complete.{bash,zsh,fish,ps1} ; yuio/complete.py:1877-1909 ; yuio/cli.py:2038-2120
- **Retrieved:** n/a (codebase, authoritative on current state)
- **Summary:** yuio already ships committed script templates carrying a `@version@` placeholder (zsh/fish/ps1; bash un-stamped). It reads a template out of the installed wheel, handling both zip and source installs, substitutes `yuio.__version__`, and installs the result via a built-in command. This is a working **precedent** for the read-from-wheel + version-stamp shape, which de-risks O1. Two limits emerged in validation. The reader reads exactly one named file (no directory walking), so copying a multi-file skill folder is new code more naturally built on `importlib.resources` (A27). And the zip-read path has no test coverage in yuio's suite, so "proven" is overstated.
- **Evidence status:** authoritative (codebase current-state anchor); not subject to the single-source web gate.
