# Skill shape & doc-reuse assessment

Evaluation of two questions about the draft yuio agent skill:

1. Is the current guidance shape (a `SKILL.md` router plus trap-first
   `references/*.md`) useful, or would human-readable tutorial docs
   (`docs/source/by_example`) be a better format for an LLM?
2. Can the skill reuse the existing docs instead of hand-maintaining reference
   files? Are the shape and contents of the human docs suitable for LLMs?

---

## Summary

**Keep the router+trap shape — it does a job the tutorial docs cannot.** The
skill's non-redundant value is the router (coverage map, trigger→reference
table, canonical-location/re-export trap table, off-map rule) and its trap-first
density: it flags code that "imports and runs but is wrong" and corrects the
docs where they are wrong. `by_example` pages are sequential happy-path
tutorials that demonstrate ~6–7 of ~40 parsers and omit the module-location
traps entirely; reformatting the skill that way would delete the two things that
make it worth loading. The current implementation has two fixable defects,
though: internal duplication (the coverage map and several traps are copied
across `SKILL.md` and the references) and format drift across the 11 reference
files.

**Reuse the docs as a checked input, not as the delivered artifact.** Wholesale
reuse fails on three independent counts — shape (the `.rst` is not
self-contained: `literalinclude` pulls code out to `examples/`, Sphinx-only
roles and directives are noise, `invisible-code-block` hides setup, `:ref:`
points into docstrings); coverage (docs omit the re-export traps and most of the
parser catalog); and accuracy (the references' highest-value content documents
where docstrings are wrong or where a fact lives only in source — copying docs
re-imports those errors, the exact failure that produced the prior draft's
falsifications). Shrink the hand-maintained surface to the un-derivable
value-add (router + traps + source-vs-doc corrections) and let the rich
docstrings carry bulk parameter detail through *check-against*, not
re-transcription.

---

## Question 1 — Is the router+trap shape useful, or should it look like `by_example`?

**The shape is right. The two formats do different jobs, and only the skill's
job needs doing for an agent.**

### What the router+trap shape does that tutorial docs don't

`SKILL.md` (208 lines / 1,614 words) is a router, not a tutorial. It carries
four things a `by_example` page structurally cannot (E5):

- a **coverage map** of which module canonically *owns* each symbol;
- a **canonical-location trap table** — the 12 highest-frequency re-export
  mistakes (`Printable` is in `yuio.string` not `yuio.io`; `ARGS_GROUP` is not
  re-exported by `yuio.app`; `Color.darken` → `AttributeError`, use
  `ColorValue`);
- a **trigger→reference routing table** so an agent loads the one relevant
  file on demand;
- an **off-map rule** telling the agent to verify uncovered symbols against
  source rather than invent a signature.

The references are **trap-first and source-cited** (`file:line` throughout).
Their distinctive content is the class of fact that makes code fail *silently* —
`Union` arm order, `_post_validate` is not `__post_init__`, exec handlers are
printf-style, `ask()` reads `/dev/tty`. Crucially, several references correct
the library's own docstrings (see Q2, accuracy). None of this is expressible as
a "here's a walkthrough" tutorial.

### Why `by_example` shape is the wrong target for the skill

The human docs are optimized for a person reading start-to-finish (E6, E8). They
teach the happy path well but (E9):

- demonstrate only ~6–7 of ~40 concrete parsers;
- carry **no** module-location/re-export traps (the skill's single biggest
  category of prevented error);
- state some calling-convention gotchas only in a class or module docstring, not
  at the point of use (mutable `default=[]`; the exec `Handler` protocol).

Two findings from the adversarial pass sharpen this. First, the trap table, the
git status semantics, and the entire `yuio.widget` low-level API have **zero**
coverage in `by_example`/`cookbook` — there is no tutorial prose to reformat for
the skill's highest-value areas, so "reformat the existing docs" would mean
writing new content from scratch there (V1). Second, `cookbook/log_tasks.rst`
itself already re-imported a docstring error the skill catches: it states the
`LogTask` non-interactive path drops "nothing," which is false
(`io.py:3904-3905` returns early). The sybil test harness did not catch it,
because the surrounding snippets are `.. skip: next`-marked and the false claim
is untested prose (V2). A "tested, runnable tutorial" format structurally cannot
catch this class of bug; trap-first framing can.

Tutorials and traps are complementary, not substitutes. The right move is not to
convert the skill into tutorials, but to keep the router+trap core and *link out*
to the tested examples rather than re-inline them (see Q2 reuse model).

### Where the current implementation hurts itself

Two defects are worth fixing regardless of the reuse decision:

- **Internal duplication (E3).** `SKILL.md`'s ~20-module coverage map is
  restated as a second 20-module table in `references/foundations.md` (reworded
  and abbreviated, not a verbatim copy — only the root row is near-identical —
  but the same enumeration that must be kept module-consistent in two places);
  9 of 12 canonical-location trap rows are restated in the routed reference; the
  `Age` example line is character-identical between `SKILL.md` and
  `foundations.md`. Cross-cutting traps #3 (`_post_validate`), #6 (printf
  handlers), and #8 (`splitlines`) each appear in *three* places — `SKILL.md`
  plus two references — and in each case those two references are the router's
  own designated co-load pair for that trigger (V12). That last point matters:
  the "a reference must stand alone when loaded" justification for restatement
  does not apply when the router always loads both files together, so the agent
  routinely sees the same fact three times in one task. Some restatement is
  still *defensible* progressive disclosure — a trap echoed in the one reference
  a trigger loads alone is fine — but the coverage-map second table and the
  three-copy traps are drift liabilities: copies age independently.
- **Format drift (E4).** The 11 "peer" reference files use three different intro
  conventions; 6 have a `See also` section and 5 don't; heading depth ranges
  from flat H1/H2 (6 files) to 10 H3 subsections (`foundations.md`); table usage
  ranges from 0 tables (5 files) to 47 rows (`foundations.md`). For files the
  routing table treats as interchangeable, the shape is not actually a shared
  template.

---

## Question 2 — Can existing docs be reused instead of hand-maintained references?

**Reuse them as a checked input the skill is derived-from and gap-checked
against — which is already the intended model — but do not ship them as the
guidance.** Three independent failure modes rule out wholesale reuse.

### 1. Shape — the `.rst` is not self-contained (E7, E10)

- `main_api/` (10 of 11 files) and `internals/` (12 of 13) are bare
  `.. automodule::` stubs. **The API reference *is* the Python docstrings.**
  Dropping `main_api/parse.rst` into context yields four lines; the parser
  catalog lives in `yuio/parse.py`'s module docstring.
- Across `by_example`+`cookbook`, 44 `.. literalinclude::` directives pull the
  actual code out to files under `examples/`. Reading the `.rst` alone shows
  directive lines where code should be.
- Sphinx-only constructs are noise or worse out of context: custom roles
  (`:flag:`, `:color-path:`), `tab-set`/`tab-item` (duplicate examples
  back-to-back with no separation), `vhs-inline` (terminal-recording DSL),
  `code-annotations`, `nice-toc`, and — most damaging — `invisible-code-block`,
  which hides the setup that makes a snippet runnable, so an LLM sees
  `MyConfig.to_json_schema(...)` used before `MyConfig` is defined. `:ref:`
  cross-refs resolve into module docstrings, broken out of Sphinx.

A `sphinx-build -b text` pass would flatten most of this (it works with no extra
config; E12), but the output still carries autodoc noise and, critically, still
lacks the router and the traps.

### 2. Coverage — docs omit the skill's highest-value content (E8, E9)

The docs *do* encode several key traps well and verbatim: `Union` arm order
(with the same doctest), `ask()` reads `/dev/tty`, `post_validate` is manual,
merge-function rules, include layering direction, asyncio-vs-threads
contextvars. But they omit the re-export/module-location traps, the full parser
catalog (~34 of ~40 parsers appear only as autodoc entries), and the exec
`Handler` calling convention in prose. These omissions overlap almost exactly
with the skill's most error-preventing material.

### 3. Accuracy — reuse re-imports the library's own doc errors (E2, E14)

This is the decisive one. The references' highest-value content is where they
**disagree with the docstrings on purpose**:

- git status method docstrings have "staged"/"unstaged" swapped
  (`exec-git.md` flags it; trust the method names);
- `LogTask`'s docstring promises a non-interactive fallback, but the
  implementation returns early and silently drops the line;
- `max_lines` default is inconsistent across `__init__` (10), docstring/examples
  (5), and the widget (5);
- `VerticalLayout.builder()` appears in the module docstring but does not exist;
- the Sphinx extension's own docstring states a stale cmd/cfg/env order.

Two more facts are effectively source-only. `yuio.widget.Option`'s
`value`-before-`display_text` field order appears in no prose at all — only in
the dataclass field declaration. The `-v`→log-level mapping's *precise per-count
table* (no flag→WARNING, `-v`→INFO, `-vv`+→DEBUG) is a dict literal in `app.py`
stated in no docstring or tutorial; the `by_example` tutorial mentions only the
`WARNING`→`DEBUG` endpoints, not that `-v` alone lands on `INFO` (V9). A
docstring-derived or docs-derived artifact would inherit every one of these —
reversed `Option` args and off-by-one verbosity are precisely the falsifications
the prior draft shipped from a "stale generated-docs snapshot" (E15). **Docs are
a thing to check against, not a thing to copy.**

### What reuse *is* viable

- **Docstrings as the check-against oracle.** They are rich — `field()`
  documents every parameter with runnable examples; `Union` carries the Str-last
  doctest; `exec` documents the printf handler and `as_line_handler` (E13). Use
  them to keep the skill honest and to source bulk parameter detail, rather than
  re-transcribing signatures by hand.
- **Tested examples by reference, not by copy.** The `examples/` scripts behind
  the `literalinclude`s are unit-tested via sybil. The skill can point at them
  (or a curated subset) instead of maintaining its own snippets that can rot.
- **The un-derivable layer stays hand-maintained, but small.** Router, the
  module-location traps, and the source-vs-doc corrections cannot be generated
  and are the whole point of the skill. Keeping *only* these by hand — and
  dropping the internal coverage-map/example duplication (E3) — shrinks the
  maintenance surface to what actually earns its keep.

---

## Recommendation

1. **Keep the shape.** The router + trap-first references are the correct format
   for an agent audience. Do not reformat as `by_example`-style tutorials.
2. **De-duplicate the layering.** Make `SKILL.md` the single home of the
   coverage map, the canonical-location trap table, and the cross-cutting traps.
   Let references be strictly additive (topic detail + topic-local traps).
   Permit a trap to be restated in *one* relevant reference for standalone
   loading; forbid full re-copies (the coverage map in `foundations.md`) and
   the same trap across multiple references.
3. **Standardize the reference template and fix stale internal citations.** One
   intro convention, a consistent `See also`/heading/table policy across all 11
   files. Replace the orphaned `(scope N)` cross-references in `exec-git.md`
   (lines 75, 246, 248, 250) — leftovers from an earlier numbering scheme,
   inconsistent with the plain-filename style every other file uses (V3). Run a
   full audit of the embedded `file:line` citations across all 11 references
   before treating the skill as production-ready; the adversarial pass verified
   the named ones but did not check every citation, and at least one class of
   stale reference was found.
4. **Reuse docs as input, not output.** Derive-from and gap-check-against the
   docstrings and narrative pages; do not ship them (or a Sphinx text build) as
   the guidance. Link to the tested `examples/` scripts instead of inlining
   snippets.
5. **On the open X/Y delivery fork:** this assessment favors **Y** (author the
   thin value-add layer) over **X** (ship a Sphinx build as the guidance),
   because X delivers the noise (Sphinx directives, autodoc stubs) and the
   errors (stale/wrong docstrings) that Q2 §3 documents.

---

## Evidence summary

Codebase findings; each stands on its citation.

- **E1** — Skill corpus size: references total 3,612 lines / 20,023 words;
  `SKILL.md` 208 lines / 1,614 words (`.agents/skills/yuio/`).
- **E2** — References are trap-first, `file:line`-cited, and deliberately correct
  the library's docstrings: git staged/unstaged swap (`exec-git.md:159-165`);
  `LogTask` silent-drop vs docstring (`tasks.md:251-258`, `io.py:3904-3905`);
  `max_lines` default mismatch (`tasks.md:246-249`);
  `VerticalLayout.builder()` nonexistent (`widgets.md:184-186`); stale Sphinx-ext
  docstring order (`auxiliary.md:321-323`).
- **E3** — Internal duplication: coverage map restated as a second 20-module
  table (reworded/abbreviated, only root row near-verbatim; `SKILL.md:86-108` vs
  `foundations.md:16-40`); 9/12 trap-table rows restated in references;
  cross-cutting traps #3/#6/#8 each in three places (`SKILL.md` + the router's
  co-load pair per `SKILL.md:138-150`); `Age` line character-identical
  (`SKILL.md:43` vs `foundations.md:91`), `LogLevel` example reused
  (`SKILL.md:57-61` vs `foundations.md:138-147`).
- **E4** — Format drift across 11 references: 3 intro conventions; 6/11 have
  `See also`; heading depth flat→10×H3; tables 0→47 rows.
- **E5** — `SKILL.md` is a router: coverage map, canonical-location trap table,
  trigger→reference routing table, 9 cross-cutting traps, off-map rule.
- **E6** — `by_example`+`cookbook` = 2,583 lines / 7,569 words; hand-written
  tutorial/recipe prose (`docs/source/by_example`, `docs/source/cookbook`).
- **E7** — `main_api` (10/11) and `internals` (12/13) are `.. automodule::`
  stubs; the API reference is the `yuio/*.py` module docstrings.
- **E8** — Docs encode several traps well/verbatim: Union order
  (`parsers.rst:473-483`), `/dev/tty` (`interactive_things.rst:252-260`),
  manual `post_validate` (`configs.rst:283-297`), merge rules
  (`configs.rst:134-149`), include layering (`configs.rst:341-357`).
- **E9** — Docs omit: re-export/module-location traps; full parser catalog
  (~6–7 of ~40 shown); exec `Handler` protocol in prose; point-of-use
  mutable-default warning.
- **E10** — `.rst` not self-contained: 44 `literalinclude` to `examples/`;
  Sphinx-only roles/directives; `invisible-code-block` hides setup; `:ref:`
  into docstrings.
- **E11** — Docstrings are the single source of truth for API reference
  (automodule stubs; `conf.py:22-35`, `main_api/*.rst`).
- **E12** — No text/markdown export target is wired
  (`poe_tasks.toml:55-63`, `-b html` only), but `sphinx-build -b text` works
  with no extra config.
- **E13** — Docstrings are rich and already carry key gotchas: `field()` params
  + examples (`config.py:858-960`); Union Str-last doctest (`parse.py:4636-4660`);
  exec printf handler + `as_line_handler` (`exec.py:38-49,95-112`).
- **E14** — Source-only facts: `Option` field order is in no prose
  (`widget.py:3373-3395`); the precise `-v` per-count table is a dict literal
  (`app.py:1283-1286`) — the tutorial states only the WARNING→DEBUG endpoints,
  not that `-v`→INFO (`interactive_things.rst:336-338`, V9). A doc/docstring-
  derived artifact inherits these and the E2 errors.
- **E15** — Prior draft shipped falsifications (reversed `Option`, off-by-one
  `-v`, fabricated SQL highlighter, nonexistent `default_factory`) from a "stale
  generated-docs snapshot" (`SKILLS_PLAN.md:3-4,17-29`); the plan's own diagnosis
  is that checking against *current* docs catches this class, but E14 shows
  doc-check alone misses source-only facts.
- **E16** — Decisions: *decided* — the skill is defined to track current
  docs/source and is gap-checked at build against freshly-derived docstrings,
  with content agent-synthesized from cited facts and confirmed against source
  (`yuio-agent-skill/artifacts/implementation-decision-log.md` D-1/D-5/D-7/D-8;
  `decision-log.md` D4/D8). *Open* — whether the shipped bundle is (X) a Sphinx
  build of the docs or (Y) hand-authored `.md`, named as two live sub-options
  and deliberately not chosen
  (`yuio-skill-delivery/artifacts/implementation-decision-log.md` D-5).

---

## Relationship to decisions already made

This assessment does not reopen settled decisions. "Track current docs/source
and gap-check against docstrings" (E16, decided) is exactly the check-against
model recommended here. The recommendation lands on the **open** X/Y delivery
fork (E16): it argues for Y and against X on accuracy and shape grounds. The
de-duplication and template-standardization recommendations are new and
independent of both forks.

---

## Validation

An adversarial pass tried to disprove the three decision-driving claims against
current source (`git status` clean on the cited files).

- **Claim A (keep the shape) — held and strengthened.** The trap table, git
  semantics, and `yuio.widget` API have no `by_example` coverage to reformat
  (V1); and the cookbook already re-imported the `LogTask` docstring error that
  the skill catches, with the test harness blind to it (V2).
- **Claim B (reuse re-imports errors) — held 6 of 7.** Every cited doc/source
  discrepancy was confirmed verbatim (V4–V8, V10). The one narrowing: the `-v`
  claim is true only for the precise per-count table; the tutorial does state
  the range endpoints (V9) — corrected in Q2 §3 and E14.
- **Claim C (duplication is a liability) — held, one overstatement corrected.**
  The coverage-map overlap is a reworded second enumeration, not the verbatim
  copy first drafted (V11) — corrected in E3 and Q1. The three-copy cross-cutting
  traps are, if anything, understated: the duplicate-carrying references are the
  router's own co-load pairs (V12).

**Confidence: high.** All findings are codebase facts standing on citations,
re-derived from current source. **Remaining risks:** the router's real-world
reference-selection behavior was verified only structurally, not by a live agent
run; and a full `file:line` citation audit across all 11 references is still
outstanding (one class of stale citation was found).
