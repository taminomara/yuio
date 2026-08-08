# IA Analysis: Can the human Sphinx docs serve an AI coding agent (so the hand-rolled skill can be dropped)?

## Scope

- **Focus area:** the human documentation surface at `/home/taminomara/p/yuio/docs/source`
  — its prose (`index.rst`, `installation.rst`, `by_example/*.rst`, `cookbook/*.rst`,
  `ext/*.rst`, `api.rst`) **and** its autodoc-rendered reference (the thin
  `main_api/*.rst` / `internals/*.rst` stubs that render docstrings from `yuio/*.py`).
- **Reference standard (desired state):** the AI agent skill at
  `/home/taminomara/p/yuio/.agents/skills/yuio` — `SKILL.md` (router) + 11
  `references/*.md`.
- **Prior art consumed in full:** the gap analysis at
  `docs/plans/yuio-skill-delivery/gap-analysis-source.md` (27 gaps; 8 Missing, 11
  Partial, 7 Divergent/Conflicting, 1 Implicit). Gap facts are accepted as given and
  cited as `GAP-NNN`; this audit assesses *structure*, not re-verifying facts.
- **Lens:** IA only, for one named audience and task (below). This is a text-first
  content set, so the `user-experience-designer` deferral does not apply.
- **Sampling:** every reference stub was enumerated (24 files, all pure `.. automodule::`
  except `main_api/util.rst` and the two `index.rst` hubs); representative prose and
  skill files read in full (`SKILL.md`, `references/config.md`, `references/foundations.md`,
  `references/app-cli.md`, `app.py` docstring, `by_example/cli.rst`); the three custom
  Sphinx extensions that generate the only cross-module surfaces (`api_ref.py`,
  `nice_toc.py`) read in full.
- **Branch:** `main`.

## Reader Context

- **Primary reader goal (JTBD):** "When I am asked to write or review Python that imports
  `yuio`, I want to recall the correct module, symbol name, signature, and behavioral
  footguns from a loaded reference, so I can emit code that imports, runs, *and is
  correct* — without reading the library source."
- **Audience segment (the one this audit is scoped to):** an AI coding agent generating
  or reviewing yuio code from a limited context window, loading only what a task needs.
  (The human docs' native audiences — sequential learners in `by_example/*` and
  reference-lookup humans on an API page — are acknowledged but are *not* the audience of
  this audit; per the brief and `gap-analysis-source.md:70-80`, no human audience is
  unserved.)
- **Tasks the agent arrives with:** (1) *pick the canonical module* to import a symbol
  from; (2) *recall a signature/default* without hallucinating; (3) *avoid a silent
  correctness trap* (a plausible wrong guess that runs but is wrong); (4) *load only the
  topic the task touches* and nothing else.
- **Arrival paths considered:** today the agent arrives via the skill's `SKILL.md` router
  and loads one `references/*.md`. The decision under audit asks whether the agent could
  instead arrive at the human docs — via a docs-fetch tool (rendered HTML), the raw `.rst`
  in the repo, the built `objects.inv` inventory, or `python -c "help(...)"` against
  installed source. Which of these is the real channel is **Open (OQ1)**.

## Content Inventory Summary

| Path | Topic type | Serves the agent? | Inbound (nav) | Outbound | Last changed |
|---|---|---|---|---|---|
| `index.rst` | landing/marketing | Front door, human-pitched | root | 7 `nice-toc` children | churned <180d |
| `main_api/index.rst` | index (Category: module) | module list + 1-line synopsis only | `index.rst` | 10 module stubs | — |
| `internals/index.rst` | index (Category: module) | "advanced" module list | `index.rst` | 13 module stubs | — |
| `main_api/{io,parse,ty,app,config,exec,git,secret,dbg}.rst` | reference (autodoc stub) | 4-line `.. automodule::` → one giant page per module | its index | none | — |
| `main_api/util.rst` | reference (hand-built) | the *only* stub with structure (constants, env-vars, magic vars) | its index | none | churned <180d (`GAP-006`, `GAP-016` still missing) |
| `internals/{cli,color,complete,widget,string,term,theme,json_schema,md,rst,hl,doc}.rst` | reference (autodoc stub) | correctness-critical modules filed under "advanced" | its index | none | — |
| `api.rst` | index (Category+Alphabet) | full object list, build-time HTML, sorted by type-then-name | `index.rst` | every object | — |
| `by_example/*.rst` (7) | tutorial (sequential) | linear narrative; not random-access | `by_example/index` | code refs | `cli`,`configs`,`interactive_things`,`hello_world` churned <180d |
| `cookbook/*.rst` (5) | task recipe | task-shaped but human-paced | `cookbook/index` | code refs | `log_tasks`(2×, carries `GAP-010`), `concurrent_tasks`(2×) churned <180d |
| `ext/sphinx.rst` | reference (autodoc stub) | Sphinx-domain docs; docstring stale (`GAP-019`) | `ext/index` | none | — |

**Skill (desired) inventory, for contrast:** `SKILL.md` carries four organizing artifacts
the human set has no equivalent of — a **Coverage map (module ownership)** table
(`SKILL.md:86-108`), a **Canonical-location traps** table (`SKILL.md:110-129`), a
**Routing** table (`SKILL.md:136-150`), and a **Cross-cutting traps** list
(`SKILL.md:152-199`) — plus an **Off-map rule** (`SKILL.md:201-208`) and a frontmatter
**activation contract** (`SKILL.md:1-14`).

**Inventory observations (seed questions):** the autodoc stubs are structurally identical
4-line files (confirmed: 22 of 24 stubs are a single `.. automodule::`/`.. autoobject::`
directive); the reference "pages" are therefore not authored artifacts but render targets,
and each renders an *entire module* as one page. There are **no orphan** reference pages
(each is reachable from its `index.rst`), but there is a systemic **dead-end**: no
reference page cross-references a related symbol in another module (the collision pairs in
`GAP-021` are the sharpest case). The only two cross-module surfaces are the `nice-toc`
hubs (Category = module, one-line synopsis) and `api.rst`'s generated object list.

## Question Log

### Arrival Path
- **Q1 [Open→OQ1]:** Through which channel does the agent read the human docs — rendered
  HTML, raw `.rst`, built `objects.inv`, or `help()` on installed source? — Materially
  changes IA-001/006/007. See OQ1.
- **Q2 [Assumed]:** Can the agent leave a page and return without losing orientation? —
  Assumed *no* for a cold arrival on an `.. automodule::` page: the page has no
  audience/prerequisite/next-step frame (see IA-007). Defensible because the stub renders
  only the module docstring + members.

### Audience Segmentation
- **Q3 [Answered]:** Do the human docs segment the AI-agent audience anywhere? — No. The
  only audience artifacts are the `nice-toc` hubs' human-facing synopses
  (`main_api/index.rst:6-36`, `internals/index.rst:6-42`) and the marketing frame
  (`index.rst:1-93`). The agent-as-reader is unaddressed; `gap-analysis-source.md:70-80`
  concurs the human docs address "a person writing Python against yuio," full stop.
- **Q4 [Answered]:** Does the skill segment it? — Yes, explicitly, in frontmatter
  (`SKILL.md:1-14`: "names its addressee as an AI coding agent").

### Reader Task (JTBD)
- **Q5 [Answered]:** Is "produce correct code without reading source" a single task or
  several? — Several competing tasks (import-location, signature recall, trap avoidance,
  selective load), each of which the skill maps to a distinct artifact and the human docs
  fold into one automodule render.
- **Q6 [Answered]:** Is the "trap" (a wrong guess + correction) a task the human content
  model serves? — No; the human reference documents what a thing *is/does* (autodoc of the
  positive API). Trap vocabulary is essentially absent from the doc set (grep: 0 hits for
  trap/gotcha/footgun/pitfall in any `.rst`; only 3 `.. warning::` admonitions across all
  prose). See IA-003.

### Usage Pattern
- **Q7 [Answered]:** Random-access lookup or linear read? — The agent needs random-access,
  selectively-loaded facts. `by_example/*` is explicitly sequential (`index.rst:104-105`
  "step-by-step guide"); the reference is one-page-per-module. Neither is chunked at the
  grain the agent loads at.

### Prior Knowledge
- **Q8 [Answered]:** What does the reference assume? — It assumes the reader already knows
  which module owns a symbol (there is no ownership index; IA-001) and reads at the module
  granularity the author organized by (`autodoc_member_order = "bysource"`, `conf.py:52`).

### Orientation
- **Q9 [Answered]:** Can a reader dropped onto `main_api/io.rst` tell who it is for and
  what to load next? — No (Context Collapse; IA-007).

### Entry-Point Density
- **Q10 [Answered]:** How many front doors, and do they lead to an ownership/routing map? —
  Three cross-module surfaces (`index.rst` nice-toc, the two module-index hubs, `api.rst`).
  None is a canonical-location or routing map; `api.rst` is Category+Alphabet
  (`api_ref.py:117-133` sorts by object type then name). See IA-001, IA-009.

### Cross-Channel Consistency
- **Q11 [Answered]:** Is the rendered reference a trustworthy single source of truth? — No.
  Seven docstring-vs-code contradictions render *into the published reference* and
  actively mislead (`GAP-010/011/012/015/017/019/020`). See IA-002.

### Decision and Action
- **Q12 [Answered]:** What decisions does the agent make where a wrong choice is silent? —
  Import location (`GAP-006/021/025`), verbatim-vs-parsed assignment (`GAP-008`),
  `env=` replace-vs-merge (`GAP-009`), `default_factory` reach (`GAP-001`). These are the
  skill's "silently produces code that runs but is wrong" class; the human docs pre-empt
  none structurally.

### Exit and Completion / Measurement
- **Q13 [Open→OQ2]:** Is the agent's context budget the binding constraint that forces
  selective loading? — If yes, the per-module giant page (IA-006) and the missing routing
  layer (IA-008) are load-bearing, not polish.
- **Q14 [Open→OQ3]:** Will the 7 docstring/code contradictions be fixed at source as part
  of this effort? — If yes, IA-002 collapses; if no, a correction layer is mandatory
  regardless of surface.

## Assumptions

- The agent's task is exactly "produce correct code without reading the library source"
  (from the brief); findability of *facts* the agent must not have to re-derive is the
  success criterion.
- Today's arrival path is the skill router; the audit evaluates whether the human surface
  can replace that router, not whether the facts exist (the gap analysis settled facts).
- The gap analysis's 27 findings — especially the 7 verified docstring-vs-code
  contradictions — are accurate as written and are not re-verified here.
- "Human docs" means the rendered docstrings **plus** the prose `.rst`, per the brief's
  structural fact that the reference content lives in `yuio/*.py` docstrings.

## Open Questions

**OQ1: Through which concrete channel would the agent consume the human docs?**
- **Why it matters:** raw `.rst` gives the agent the 4-line stub (useless — the content is
  in the docstring, elsewhere); rendered HTML gives one enormous per-module page; the built
  `objects.inv` gives a name→URL map with no ownership/trap semantics; `help()` needs the
  package installed. Each implies a different remediation.
- **Findings affected:** IA-001, IA-006, IA-007.
- **How to resolve:** a product decision on the delivery mechanism + a quick test of what a
  docs-fetch tool actually returns for `main_api/io.rst`.

**OQ2: Is the agent's context window the binding constraint (must selective loading be preserved)?**
- **Why it matters:** determines whether IA-004/006/008 are must-fix or track-and-improve.
- **Findings affected:** IA-004, IA-006, IA-008.
- **How to resolve:** state the target context budget and the largest single reference the
  agent may load at once.

**OQ3: Will the 7 docstring-vs-code contradictions be corrected at the source?**
- **Why it matters:** if the docstrings are fixed, the rendered reference becomes a safe
  source and IA-002 shrinks dramatically; if not, *any* surface built on those docstrings
  (including the human docs) inherits the bug and needs a standing correction layer — which
  is exactly what the skill's trap tables are.
- **Findings affected:** IA-002, IA-003.
- **How to resolve:** maintainer decision + a docstring-vs-code lint (see Prevention).

## Summary

Audited the human Sphinx surface as if an AI coding agent were its consumer. The human
docs carry the *facts* (the gap analysis already showed this) but not the *architecture*
the agent needs: there is no module-ownership or canonical-vs-re-export index, the "trap"
content type is structurally foreign to an autodoc reference (0 trap-vocabulary hits in any
`.rst`), cross-cutting footguns that span modules have no home in a per-module layout, and
seven docstring-vs-code contradictions render straight into the published reference,
making the rendered docstrings unsafe as a standalone source of truth. Verdict: dropping
the skill outright is **ill-advised**; the correct move is **partial** — port the fact
gaps into docstrings and add a canonical-location reference page and per-module "common
mistakes" blocks, but keep a thin skill-shaped surface for the routing/activation contract
and the cross-cutting trap index, which are inherently skill-shaped.

| Severity               | Count |
|------------------------|-------|
| Blocks comprehension   | 3     |
| Degrades comprehension | 5     |
| Friction               | 3     |
| Polish                 | 0     |

Open Questions: 3 (must be answered before findings are fully actionable)

Full analysis written to: `/home/taminomara/p/yuio/docs/plans/yuio-skill-delivery/ia-findings.md`

## Findings

### Protocol 1 — Critical Inquiry and Reader Context

See the Question Log and Open Questions above. The controlling inquiry result: the human
docs have exactly one imagined reader ("a person writing Python against yuio",
`gap-analysis-source.md:70-80`), and every structural gap below traces to that single
audience assumption never being widened to the agent-as-reader.

---

**IA-001: No canonical-location / module-ownership index anywhere in the human docs**
- **Principle:** Rosenfeld/Morville organization + navigation systems; LATCH (the only
  Category surface is "module name", never "which module *owns* this symbol"); information
  scent; anti-pattern **TOC-As-Architecture**.
- **Location:** the only cross-module surfaces are `docs/source/index.rst:99` (`nice-toc`
  of 7 top-level sections), `docs/source/main_api/index.rst:6-36` and
  `docs/source/internals/index.rst:6-42` (module list + one-line synopsis), and
  `docs/source/api.rst:1-5` (`.. api-ref:: yuio :filter: yuio.ext`, rendered by
  `_extensions/api_ref.py`, sorted by object-type-then-name at `api_ref.py:117-133`).
  None encodes ownership. Contrast the skill's `SKILL.md:86-108` (Coverage map) and
  `SKILL.md:110-129` (Canonical-location traps).
- **Evidence:** The skill's single highest-value artifact is the statement "The single
  biggest drift is attributing a symbol to a module that only re-exports it"
  (`SKILL.md:112-113`), backed by a 13-row trap table (`Printable`→`yuio.string` not
  `yuio.io`; `WithMeta`→`yuio.parse` not `yuio.complete`; `ARGS_GROUP`→`yuio.cli` not
  `yuio.app`; `Option`/`Map`/`Apply` = two distinct types; `Task.Status` with no
  `yuio.io.Status`). The human docs encode this only *implicitly* — by the physical page a
  symbol renders on — and `conf.py` sets no `:imported-members:`, so a re-export appears on
  the re-exporting module's page only when an author *manually* pulls it in (e.g.
  `.. autofunction:: field` at `yuio/app.py:90`, but `Option` is never pulled into the app
  page). The agent has no page to consult that says "import `X` from module `Y`."
  This is the structural umbrella over `GAP-006`, `GAP-021`, `GAP-025`.
- **Reader Impact:** The agent's most frequent task (Q5, Q12) is "which module do I import
  this from." With no ownership index it must guess from training priors and will attribute
  a symbol to the wrong module or reach for a non-existent re-export — the exact
  silent-import-error / wrong-type class the skill exists to prevent. Arriving from a
  code-review prompt, the agent has nowhere in the human docs to verify the guess short of
  reading source (which the task forbids).
- **Related questions:** Q3 (answered), Q8 (answered), Q10 (answered), Q12 (answered), OQ1 (open).
- **Severity:** Blocks comprehension.
- **Remediation:** Add one hand-authored reference page — `main_api/canonical_locations.rst`
  (a "where does each symbol live" table with a re-export-trap column) — as a peer of
  `main_api/util.rst` (which proves the pattern is already accepted here). This is a direct
  port of `SKILL.md:86-129` into the human surface.

---

**IA-002: The rendered reference actively contradicts the code in seven places — docstrings are unsafe as the agent's single source of truth**
- **Principle:** Protocol 9 cross-reference / content integrity; Dan Brown's principle of
  **Front/consistency** (the doc surface and the system it describes must agree);
  information scent (a confident-but-wrong label is worse than no label).
- **Location:** the seven Divergent/Conflicting gaps, each rendering directly into a
  published page: `GAP-010` (`LogTask.channel` fallback claim, `yuio/io.py:3914-3934` →
  `main_api/io.rst`, and repeated in prose at `cookbook/log_tasks.rst`), `GAP-011`
  (`LogTask.max_lines` default 5-vs-10 self-contradiction, `yuio/io.py:3915-3980`),
  `GAP-012` (`git.Status` staged/unstaged docstrings inverted, `yuio/git.py:1197-1249` →
  `main_api/git.rst`), `GAP-015` (`Literal.__yuio_to_dash_case__` no-op,
  `yuio/parse.py:2697-2731`), `GAP-017` (`VerticalLayout.builder()` example that raises
  `AttributeError`, `yuio/widget.py:2324-2340` → `internals/widget.rst`), `GAP-019`
  (Sphinx `cli:any` search order inverted, `yuio/ext/sphinx/__init__.py` →
  `ext/sphinx.rst`), `GAP-020` (`hl()`/`Hl` `syntax=` instance support that doesn't work,
  `yuio/string.py:3720-3735`).
- **Evidence:** These are not omissions — they are the reference telling the agent
  something false with full authority. `GAP-012`'s four docstrings are "exactly inverted";
  `GAP-017`'s documented idiom "would raise `AttributeError` if copy-pasted verbatim." The
  human docs have no correction layer; the skill's trap tables *are* that layer
  (`SKILL.md:110-129` + per-topic files). `cookbook/log_tasks.rst` was touched twice in the
  last 180 days (`882b30f`, `fafc44b`) and still carries the `GAP-010` misclaim, so churn
  is not catching it.
- **Reader Impact:** An agent trusting the rendered docstring (the whole premise of
  "consume the human docs directly") will invert a staged/unstaged git check, emit a
  `VerticalLayout.builder()` call that crashes, or rely on a CI-visible `t.channel.info`
  that is silently a no-op. This is the strongest single argument against dropping the
  skill: the skill is currently the *only* surface that says "trust the code, not this
  docstring."
- **Related questions:** Q11 (answered), Q14 (open, OQ3).
- **Severity:** Blocks comprehension.
- **Remediation:** Fix the seven docstrings/examples at source (this also fixes the human
  reference for humans). Until then, the correction cannot be dropped — it must live
  somewhere. If OQ3 is "yes, fix at source," IA-002 largely closes; if "no," a
  skill-shaped trap surface remains mandatory.

---

**IA-003: The "trap" content type is structurally foreign to an autodoc reference — the human content model has no slot for "a wrong guess + its correction"**
- **Principle:** DITA topic-type boundary + content model; the missing type is neither
  concept, task, nor reference. Anti-pattern adjacency to **Curse-of-Knowledge** (the docs
  document the API as the author knows it, never the mistake a differently-trained reader
  will make).
- **Location:** the content-model evidence is quantitative: across all `docs/source/**.rst`
  there are **0** occurrences of trap/gotcha/footgun/pitfall vocabulary and only **3**
  `.. warning::` admonitions total; the positive-only autodoc stubs (`main_api/app.rst:1-4`
  et al.) render whatever the docstring asserts and have no affordance for "readers coming
  from `dataclasses` will reach for `default_factory=` — it does not exist" (`GAP-001`),
  "`Config(n='5')` assigns verbatim, no parser runs" (`GAP-008`), or "`env=` replaces the
  whole child environment, dropping `PATH`" (`GAP-009`).
- **Evidence:** The skill's dominant content type is precisely this: `GAP-008` is filed as
  "Cross-cutting traps #1" (`SKILL.md:157-160`); `GAP-001`'s desired state is a bolded
  "**There is no `default_factory=`**" warning. `field()`'s docstring
  (`yuio/config.py:900-970`) "documents every real parameter... but never states that
  `default_factory` does not exist" (`GAP-001`) — an autodoc reference can only document
  what *is*, not warn against what a reader will wrongly assume. Note the raw material
  exists in scattered docstring `.. warning::` blocks (13 in `io.py`), but they are not a
  *type* with a consistent home; they are ad hoc.
- **Reader Impact:** The agent's failure mode is the plausible-but-wrong guess that "runs
  but is wrong" (Q6, Q12). A reference that never names the wrong guess cannot inoculate
  against it; the agent emits `default_factory=list`, `env={"FOO":"bar"}`, or
  `MyConfig(n="5")` and gets a silent type/behavior error. This content type does not
  "port cleanly" into autodoc — it needs an authored slot.
- **Related questions:** Q6 (answered), Q12 (answered), OQ3 (open).
- **Severity:** Blocks comprehension.
- **Remediation:** Introduce a first-class, repeatable topic slot — e.g. a "Common
  mistakes" `.. warning::`-style block appended per module docstring (or a hand-authored
  `Pitfalls` subsection on each `main_api/*.rst`). This is authorable in Sphinx, but it is
  a *new content type the model does not currently carry* — the porting cost is real and is
  the crux of Q2 in the brief.

---

**IA-004: Cross-cutting traps span modules and have no home in a per-module autodoc layout**
- **Principle:** EPPO + faceted/polyhierarchical classification (a fact that belongs to
  N modules cannot live on one module page); anti-pattern **Category Fiction** (module
  boundary is the author's axis, not the reader's).
- **Location:** `SKILL.md:152-199` lists 9 cross-cutting traps each tagged with the modules
  it spans — e.g. #1 "(config + parse)", #2 `Union` arm order "(parse + config fields +
  ask)", #6 printf-style stream handlers "(exec + git + tasks + logging)", #9 "read
  `/dev/tty`, never redirected stdin (io-interaction)". The human layout has one page per
  module (`main_api/index.rst`, `internals/index.rst`); a trait spanning
  parse+config+ask+exec has no page that owns it.
- **Evidence:** `GAP-008` ("Parsing happens only on the type-hint pipeline") is explicitly a
  cross-cutting trap in the skill but, in the human docs, would have to be simultaneously
  present in `config.py`, `parse.py`, and `io.py` docstrings to reach every arrival point —
  and the gap analysis finds it in none of them. The per-module `.. automodule::` model
  cannot express polyhierarchy: a symbol renders once, on its home module page.
- **Reader Impact:** An agent that loads only `references/parse.md`-equivalent content
  (i.e. `main_api/parse.rst`) for a parsing task never sees the config-side consequence of
  the same rule. The skill solves this by hoisting the 9 traps into the always-loaded
  router body; the human layout has no always-loaded band.
- **Related questions:** Q5 (answered), Q7 (answered), OQ2 (open).
- **Severity:** Degrades comprehension.
- **Remediation:** A single hand-authored `main_api/cross_cutting_traps.rst` (port of
  `SKILL.md:152-199`), linked from every module index. This is the second inherently
  skill-shaped artifact — it resists living *inside* any one module's docstring.

---

**IA-005: The `main_api` vs `internals` split is Category Fiction for the agent — correctness-critical modules are filed under "advanced"**
- **Principle:** organization system defensibility (LATCH Category chosen on the author's
  "primary interface vs advanced" axis, not the reader's task); anti-pattern
  **Category Fiction**; Progressive-Disclosure Failure (required knowledge behind an
  "advanced" label).
- **Location:** `docs/source/internals/index.rst:1-42` is titled "Lower-level Details /
  APIs for advanced use-cases" and contains `cli`, `string`, `term`, `color`, `complete`,
  `widget`, `json_schema` — every one of which the skill's coverage map treats as routine:
  `yuio.cli` owns `Option` and the group singletons (`SKILL.md:90`), `yuio.string` owns
  `Printable`/`colorize`/`ColorizedString` (`SKILL.md:95`), `yuio.complete` owns the
  completers routed from ordinary app tasks (`SKILL.md:100`, routing row
  `SKILL.md:138`), `yuio.json_schema` is co-loaded with `config` (`SKILL.md:140`).
- **Evidence:** The skill's routing table (`SKILL.md:136-150`) sends a plain "build an app"
  task to `app-cli` which co-loads `parse` and references `yuio.cli`/`yuio.complete` — i.e.
  three of the "internals" modules are needed for the most basic task. The human split
  implies the agent can ignore `internals/*` for routine work; it cannot.
- **Reader Impact:** An agent honoring the "primary vs advanced" signal under-loads:
  it consults `main_api/*` for an app task and misses that `Option`, completers, and
  `ColorizedString` semantics live under `internals/*`. The organizing axis actively
  mis-routes the agent's foraging.
- **Related questions:** Q7 (answered), Q8 (answered).
- **Severity:** Degrades comprehension.
- **Remediation:** Re-label from "primary/advanced" to task-relevance, or (cheaper) have
  the canonical-locations index (IA-001) span both trees flat so the agent never relies on
  the primary/advanced boundary to decide what to load.

---

**IA-006: Each reference "page" renders an entire module as one page — Wall of Text with no selectively-loadable sub-topic**
- **Principle:** anti-pattern **Wall of Text**; progressive disclosure; information
  foraging (scent must let a forager grab a sub-section, not the whole module).
- **Location:** every reference stub is a single directive — `main_api/io.rst:1-4`
  (`.. automodule:: yuio.io`) renders ~267 class/def definitions from `yuio/io.py`;
  `internals/widget.rst:1-4` renders ~265 from `yuio/widget.py`; `main_api/parse.rst`
  renders ~596. With `autodoc_member_order = "bysource"` (`conf.py:52`) these are emitted
  in source order, so the first scannable API headings are far apart and unordered by task.
- **Evidence:** The skill deliberately does the opposite: it splits `yuio.io` across three
  files (`io-output.md`, `io-interaction.md`, `tasks.md` — see the coverage map row
  `SKILL.md:94` and routing `SKILL.md:139/142/144/145`) so an agent loads only the ~1/3 it
  needs. The human page cannot be partially loaded — it is one page per module by
  construction.
- **Reader Impact:** If the agent's context budget is the binding constraint (OQ2), loading
  `main_api/io.rst` to answer an `ask()` question also pulls every `Task`, `MessageChannel`,
  logging, and print symbol — the selective-load property the skill sells
  (`SKILL.md:18-22` "load the file a task routes to") is lost.
- **Related questions:** Q7 (answered), Q13 (open, OQ2), OQ1 (open).
- **Severity:** Degrades comprehension.
- **Remediation:** Split the largest module references (`io`, `parse`, `widget`) into
  task-scoped autodoc stubs that pull named members (`.. autoclass::` per cluster) instead
  of one `.. automodule::` — mirroring the skill's io-output/io-interaction/tasks split.
  Depends on OQ1 (only worthwhile if the agent consumes at page granularity).

---

**IA-007: Landing cold on an automodule page fails EPPO — no audience, prerequisite, or "what to load next" frame (Context Collapse)**
- **Principle:** Mark Baker's Every-Page-Is-Page-One; anti-pattern **Context Collapse**;
  Dan Brown's principle of Disclosure (orientation first).
- **Location:** `main_api/io.rst`, `internals/widget.rst`, `main_api/parse.rst` (and every
  4-line stub) render the module docstring's first lines straight into API examples. E.g.
  `yuio/app.py:8-56` opens with "This module provides base functionality..." then
  immediately a code block and `.. autofunction::` — no statement of prerequisites, no
  "if you want config loading go here," no next-step. Contrast every skill reference, which
  opens with an explicit scope + cross-load line (`references/foundations.md:1-4`:
  "Parser inventory... -> `references/parse.md`"; `references/config.md:1-12` states
  canonical ownership and what the file does/doesn't cover up front).
- **Evidence:** The skill files are engineered for cold arrival (each states what it covers,
  what it defers, and where to go); the automodule stubs inherit only whatever the module
  docstring happens to open with, which is written for a reader who already chose that
  module.
- **Reader Impact:** An agent arriving via `objects.inv`/search on `yuio.io.raw` lands on
  the middle of a 267-symbol page with no signal of prerequisites or sibling topics
  (`raw()`'s two-implementation split, `GAP-023`, is exactly the kind of context the page
  never frames). It cannot orient or decide what else to load.
- **Related questions:** Q2 (assumed), Q9 (answered), OQ1 (open).
- **Severity:** Degrades comprehension.
- **Remediation:** Add a short orientation stanza (audience, prerequisites, related
  modules, "load X for Y") to the top of each module docstring — cheap, and it also helps
  humans. Does not require restructuring autodoc.

---

**IA-008: The router's activation contract and off-map discipline have no home in human docs — this is inherently skill-shaped**
- **Principle:** navigation/wayfinding system + Hackos audience-task mapping; the artifact
  is a *routing and epistemic-behavior contract*, not documentation content.
- **Location:** `SKILL.md:1-14` (frontmatter `description`: "Use when the request names
  yuio, when `import yuio` / `yuio.*` appears... Does not apply to generic argparse/click,
  pydantic, or rich work when no yuio is present"); `SKILL.md:136-150` (routing table
  mapping *triggers the agent sees in a prompt/codebase* to a reference file);
  `SKILL.md:201-208` (Off-map rule: "A symbol not on the coverage map is uncovered. Before
  using it, verify it against the installed yuio source... do not infer").
- **Evidence:** None of these are statements about yuio's API — they are instructions to
  the *reader-agent* about when to activate, which file to open, and how to behave when
  knowledge is absent. Human docs have no equivalent surface and structurally cannot host
  one: a Sphinx page has no notion of "load me when the user's prompt mentions X" or "when
  in doubt, go read source." The human `index.rst:1-93` is a marketing/orientation front
  door, not an activation trigger.
- **Reader Impact:** Even a perfectly-ported reference (IA-001/003/004 all fixed) still
  leaves the agent with no rule for *when* to consult it or *what to do off-map*. Dropping
  the skill deletes the only surface that tells the agent "you don't know this — verify,
  don't hallucinate," which is the single most correctness-protective instruction for the
  agent's task.
- **Related questions:** Q1/OQ1 (open), Q4 (answered), Q13/OQ2 (open).
- **Severity:** Degrades comprehension.
- **Remediation:** Keep a thin skill (or equivalent agent-instruction file) whose *only*
  residual job is the activation contract + routing table + off-map rule, pointing into the
  (now agent-ready) human docs. This is the part that does **not** port into Sphinx.

---

**IA-009: Reference ordering is by source layout, not by reader task or alphabet**
- **Principle:** LATCH — source order is none of Location/Alphabet/Time/Category/Hierarchy
  as the reader would pick; **Category Fiction** (author's file layout as the ordering
  axis).
- **Location:** `docs/source/conf.py:52` `autodoc_member_order = "bysource"`; the effect is
  that `main_api/parse.rst` (596 defs) and `internals/widget.rst` (265 defs) emit members
  in the order the maintainer wrote the module.
- **Evidence:** `api.rst`'s generated index does impose a partial order (type then name,
  `_extensions/api_ref.py:117-133`), but the per-module pages the agent actually reads use
  source order. Neither axis is task-oriented (Hackos), so an agent scanning for "the
  parser for a `Union`" or "the print function that goes to stdout" has no predictable
  landing position.
- **Reader Impact:** Foraging cost: the agent must linearly scan a large page because
  neither the ordering nor a task-index predicts where a symbol sits. Lower-impact than the
  Blocks findings because the fact is present once found.
- **Related questions:** Q7 (answered), Q8 (answered).
- **Severity:** Friction.
- **Remediation:** Consider `alphabetical` member order for reference lookup, or (better)
  the task-scoped splits from IA-006; smallest change is leaving it and relying on the
  IA-001 index for entry.

---

**IA-010: Module docstrings blend concept + tutorial + reference in one pass**
- **Principle:** DITA topic-type boundary; anti-pattern **Everything-at-Once Intro** /
  **Reference-As-Tutorial**.
- **Location:** `yuio/app.py:8-240` — the module docstring interleaves concept ("Yuio's CLI
  applications have functional interface"), tutorial (worked `@app` example with
  `.. code-annotations::` at `:38-42`), and reference (`.. autofunction:: app`,
  `.. autoclass:: App`, the App-settings `.. autoattribute::` block at `:135-162`) in a
  single linear render into `main_api/app.rst`.
- **Evidence:** The skill separates these: conceptual "Building an app" prose in
  `references/app-cli.md:17-70`, distinct from the coverage-map reference in `SKILL.md`.
  For a human learner the blend is fine; for an agent doing random-access lookup it means a
  reference fact (e.g. which App settings are typed kwargs — `GAP-003`) is embedded in
  narrative rather than a scannable table.
- **Reader Impact:** The agent scanning for a signature must read past tutorial prose;
  reference and task content at equal visual weight slows the "recall a signature" task
  (Q5). Modest, because the facts are present.
- **Related questions:** Q6 (answered), Q7 (answered).
- **Severity:** Friction.
- **Remediation:** Where a reference fact is currently narrated (App-settings typing,
  exit-code table `GAP-005`), lift it into a table/definition-list within the docstring;
  leave the tutorial prose for `by_example/`.
- **Note:** This is the one place a minimalism sweep (Protocol 8) and the agent's needs
  point *opposite* directions — the trap content (IA-003) *adds* material a human minimalist
  might cut. The resolution is topic-type separation, not deletion.

---

**IA-011: Same-named, distinct types are never cross-referenced from either definition**
- **Principle:** EPPO bidirectional cross-references; navigation (contextual) — a page must
  point to its confusable neighbor.
- **Location:** `yuio/complete.py:841-847` (`Option(completion, comment)`) and
  `yuio/widget.py:3373-3378` (`Option(value, display_text)`) render on
  `internals/complete.rst` and `internals/widget.rst` respectively with no cross-link;
  likewise `yuio.parse.Map`/`Apply` vs `yuio.widget.Map`/`Apply`; `Task.Status` with no
  `yuio.io.Status`. This is `GAP-021`/`GAP-026`, reframed as a navigation-integrity defect.
- **Evidence:** The skill hoists these into the canonical-location trap table
  (`SKILL.md:127-129`). In the human docs each type is individually correct but "None of
  the docstrings cross-reference the identically-named counterpart" (`GAP-021`).
- **Reader Impact:** An agent that read `yuio.widget.Option(value, display_text)` and later
  writes `yuio.complete.Option(...)` applies the wrong field order — a `TypeError` or, if
  both are two-arg, a silently swapped-argument bug. No page warns of the collision.
- **Related questions:** Q12 (answered).
- **Severity:** Friction.
- **Remediation:** Add reciprocal `.. seealso::` cross-references between the confusable
  pairs; or (preferred) let the IA-001 canonical-locations page carry a "distinct types"
  column, which is where the skill already puts it.

---

### Protocol-by-protocol coverage

> **Protocol 2 — Content Inventory:** Executed; see Content Inventory Summary. Enumerated
> all 24 reference stubs (22 pure `.. automodule::`), 7 tutorials, 5 recipes, 3 hub pages,
> `api.rst`. No orphans; systemic dead-ends (no inter-module cross-refs) feed IA-011.

> **Protocol 3 — Audience & Task Analysis:** Executed; the single-audience assumption
> (Q3) is the root of IA-001/003/005/008. **Audience-of-One** anti-pattern confirmed: the
> human set imagines one reader and the agent's tasks (import-location, trap-avoidance,
> selective-load) are unserved by structure.

> **Protocol 4 — Topic Typing & Information Model:** Executed; the "trap" type has no slot
> (IA-003) and concept/tutorial/reference are blended in docstrings (IA-010).

> **Protocol 5 — Hierarchy & Progressive Disclosure:** Executed; the primary/advanced
> split mis-routes (IA-005) and single-module pages defeat selective disclosure (IA-006).

> **Protocol 6 — Labeling & Navigation Systems:** Executed; no ownership/routing index
> (IA-001, IA-008), source-order labeling (IA-009), missing contextual cross-refs (IA-011).

> **Protocol 7 — Every-Page-Is-Page-One:** Executed; cold arrival on automodule pages
> fails orientation (IA-007) and cross-cutting facts have no page (IA-004).

> **Protocol 8 — Minimalism Sweep (Carroll):** Executed. For the *human* audience the
> `by_example/*` preambles are appropriate task scaffolding, not throat-clearing, so no cut
> is warranted there. The salient result is the inverse of minimalism: the agent needs
> *added* trap/correction content (IA-003) and *added* orientation stanzas (IA-007) that a
> minimalist pass would not surface. Recorded rather than omitted because the tension
> itself is the finding — see IA-010's note. **No standalone minimalism finding.**

> **Protocol 9 — Recency & Cross-Reference Integrity (internal cross-refs only):** Executed
> via `git log --since="180 days ago"`. Churn concentrates in `by_example/configs.rst` (3×),
> `cookbook/log_tasks.rst` (2×), `cookbook/concurrent_tasks.rst` (2×), `main_api/util.rst`
> (1×). Integrity: `cookbook/log_tasks.rst` was edited twice yet still carries the
> `GAP-010` misclaim, and `main_api/util.rst` was edited yet still omits `GAP-006`/`GAP-016`
> — churn is not catching content-vs-code drift. The 7 docstring-vs-code contradictions
> (IA-002) are the dominant integrity failure. The skill/plans are untracked (`git status`:
> `?? .agents/`, `?? docs/plans/`), so no skill-side recency is available.

## IA Improvement Summary

### What Was Found

The human docs already carry the *facts* (the gap analysis proved coverage is broadly
complete). What they lack is the *architecture* an AI agent needs to consume them without
reading source:

- No module-ownership / canonical-vs-re-export index exists anywhere (IA-001); the only
  cross-module surfaces organize by module name or by type+alphabet, never by ownership.
- The rendered reference actively contradicts the code in seven verified places, making the
  docstrings unsafe as a standalone source of truth (IA-002).
- The "trap" content type — a plausible wrong guess plus its correction, the skill's
  dominant type — has no slot in an autodoc reference (IA-003); trap vocabulary is
  effectively absent from the entire doc set.
- Facts that span modules have no home in a one-page-per-module layout (IA-004), and
  correctness-critical modules are filed under "advanced/internals" (IA-005).
- Each module renders as one un-partitionable page (IA-006) with no cold-arrival
  orientation (IA-007), and confusable same-named types never cross-reference (IA-011).
- The router's activation/off-map contract is inherently skill-shaped and cannot live in
  Sphinx at all (IA-008).

### How to Improve

Ordered by severity and reach:

1. **Fix the seven docstring/example contradictions at source** (IA-002). Highest
   correctness payoff, and it repairs the human reference for humans too. Resolves OQ3.
2. **Add a `canonical_locations` reference page** (IA-001) — a symbol→owning-module table
   with a re-export-trap and a "distinct types" column, ported from `SKILL.md:86-129`.
   Model it on the already-accepted hand-authored `main_api/util.rst`.
3. **Introduce a repeatable "Common mistakes" block per module** (IA-003) — a first-class
   `.. warning::`-style slot appended to each module docstring, so the trap type has a home.
   This is a genuine content-model addition, not a reshuffle.
4. **Add a `cross_cutting_traps` page** (IA-004), linked from every module index — port of
   `SKILL.md:152-199`; it owns the facts that no single module page can.
5. **Split the three largest module references** (`io`, `parse`, `widget`) into task-scoped
   stubs (IA-006), and **add a one-paragraph orientation stanza** to each module docstring
   (IA-007). Gate on OQ1/OQ2 (only worthwhile if the agent loads at page granularity under
   a context budget).
6. **Flatten the primary/advanced boundary** for lookup (IA-005), **reconsider member
   order** (IA-009), **lift narrated reference facts into tables** (IA-010), and **add
   reciprocal `seealso` cross-refs** for confusable types (IA-011).

Proposed target shape (additions, not a rewrite):

```
docs/source/
  main_api/
    canonical_locations.rst   # NEW  (IA-001) symbol → owner + re-export/collision traps
    cross_cutting_traps.rst   # NEW  (IA-004) the 9 module-spanning footguns
    io.rst → io_output.rst / io_interaction.rst / tasks.rst   # SPLIT (IA-006)
    <each module docstring gains an orientation stanza (IA-007)
     and a "Common mistakes" block (IA-003)>
  (a thin agent-instruction file retains ONLY the activation contract +
   routing table + off-map rule — IA-008 — pointing into the above)
```

### How to Prevent This Going Forward

- **Docstring-vs-code lint** (catches the IA-002 class): a doctest/CI check that the
  signatures and defaults asserted in docstrings match the actual objects (e.g. assert
  `LogTask.__init__` default `max_lines` equals the docstring's stated default; assert
  documented example calls like `VerticalLayout.builder()` resolve). This is the single
  highest-leverage guard.
- **A "Common mistakes / traps" section in the module-docstring template**, so the content
  type (IA-003) is authored by default rather than retrofitted.
- **A canonical-location table generated from `__all__` + `__module__`** and diffed in CI,
  so re-export drift (IA-001, IA-011) is caught mechanically.
- **Content-inventory hygiene at release**: when a module gains a symbol, the ownership
  table and cross-cutting-trap page are updated in the same PR (the churn evidence in
  Protocol 9 shows edits currently ship without catching content drift).

### Balancing Shipping vs Improving

- **Must-fix before the skill can be dropped for the agent's task:** IA-002 (fix the 7
  contradictions) and IA-001 (ownership index). Without these the agent will emit wrong
  imports and trust false docstrings — the exact failures the skill prevents.
- **Must-exist-somewhere, inherently skill-shaped (do not attempt to port):** IA-008
  (activation + off-map contract) and the always-loaded band of IA-004 (cross-cutting
  traps). Keep a thin skill/agent-instruction file for these even after the docs absorb
  everything else.
- **Track-and-improve (real value, not blocking):** IA-005, IA-006, IA-007, IA-009,
  IA-010, IA-011. These lower foraging cost and are worth doing, but the agent can succeed
  without them once the Blocks findings are closed.

**Bottom-line verdict (Q4 of the brief):** "adjust the human docs so the skill can be
dropped" is a **partial** move, not an all-or-nothing one. The fact-level and
canonical-location content ports cleanly into hand-authored reference pages and per-module
"common mistakes" blocks; but two things are inherently skill-shaped and resist living in
Sphinx — the **activation/off-map routing contract** (IA-008) and the **always-present
cross-cutting trap band** (IA-004) — and the reference's **integrity problem** (IA-002)
must be fixed at source regardless of surface. Recommendation: port the reference-shaped
content into the human docs, fix the docstrings, and keep a much thinner skill whose only
residual job is routing + off-map discipline. Dropping the skill entirely is ill-advised;
shrinking it to the routing/trap-index layer is sound.

## Proposed New Gaps

None. Every structural weakness above is an IA/architecture property of the human surface,
not a *fact* the skill states that the gap analysis missed. The analyzer's fact-level
coverage (27 gaps, incl. the 7 contradictions) is accepted as complete for the purpose of
this audit; the findings here are the architecture the facts would need to live in.
