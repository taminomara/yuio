---
title: "Gap Analysis: yuio human documentation vs AI agent skill"
comparison_direction: "yuio human documentation (current state) -> yuio AI agent skill (desired state)"
scope: "Whether the human Sphinx docs (prose plus the docstrings the API reference renders) already cover the correctness-critical facts the AI agent skill carries; excludes content only the human docs have and the deep parser/Sphinx-domain internals noted at the end."
generated: "2026-08-02"
generated_by: "han-core:gap-analysis"
sections_included:
  - executive_summary
  - indexed_gaps
  - technical_details
  - swarm_findings
---

# Gap Analysis: yuio human documentation vs AI agent skill

## How to Read This Report

This report compares the **yuio human documentation** (what exists today) against the **yuio AI agent skill** (the reference set of facts we checked coverage against). It is layered, so you can stop at any section and still have a complete picture at that level of detail:

- **Section 1 — Executive Summary.** The shape and magnitude of the gap in plain language, plus a "Where to start" view for the decision you're making. Read this if you have two minutes.
- **Section 2 — Indexed Gaps.** Every gap, individually titled and explained in plain language, with a stable ID (e.g., `G-007`). Read this if you need to discuss specific gaps.
- **Section 3 — Technical Details.** Engineering-grade fidelity for each gap: where it lives in the source, what would change, and the effort to close it. Read this if you are doing the edits.
- **Section 4 — Swarm Findings.** How six secondary analyses corroborated, contradicted, or enriched the primary list, with per-gap confidence. Read this to know which gaps are most certain, and to see the one caveat that applies to the whole report.

Every gap has a stable ID. Sections 3 and 4 reference those IDs. If a gap appears in Section 2 as `G-007`, its technical detail is under `G-007` in Section 3 and its swarm commentary under `G-007` in Section 4.

**Gap categories used throughout:**
- **Missing** — the AI skill covers it; the human docs do not.
- **Partial** — both cover the topic, but the human docs leave out the correctness-critical detail.
- **Divergent** — both cover it, but the human docs state something the code contradicts.
- **Implicit** — the AI skill assumes it; the human docs are simply silent on the absence.

---

## 1. Executive Summary

**Bottom line:** it is **not safe to drop the skill as things stand**, even though the human documentation already carries the large majority of the facts the AI skill teaches.

Ten places state something the software does differently, and those must be corrected first. They mislead human readers as much as they mislead an AI.

A small residue of cross-topic "watch out for this" knowledge also has no natural home in the per-topic reference.

The sound move is a **partial** one: fix the contradictions, move the buried facts into the reference, and keep a much thinner guide for the handful of things a conventional reference cannot hold.

> Plain language only. No file paths, function names, or line numbers here; those live in Section 3.

**Magnitude at a glance:**

| Category    | Count | Plain-language meaning                                                     |
|-------------|-------|---------------------------------------------------------------------------|
| Missing     | 8     | Facts the AI skill teaches that the human docs never state.               |
| Partial     | 10    | Topics the human docs cover but without the detail that prevents a mistake.|
| Divergent   | 10    | Places the human docs state something the software contradicts.  |
| Implicit    | 1     | A "this thing does not exist" fact the human docs never had reason to state.|
| **Total**   | **29**| One further finding (G-002) was withdrawn on review and is not counted here.|

**Where to start (skill judgment for your stated purpose: decide whether to adjust the human docs for AI consumption and drop the hand-rolled skill, or keep the duplication):**

> This is the skill's own prioritization for your stated purpose, layered on top of the neutral gap list below. It adds no gaps and changes no categories or confidence. These five, in order, most determine your answer.

- **G-010** — The docs promise that progress-log lines still appear in automated runs, but the software silently drops them. Until this is fixed, pointing an AI (or a human) at the docs teaches a real logging bug. This is the clearest case that the docs must be *repaired* before they can serve anyone.
- **G-012** — The descriptions of "staged" versus "unstaged" git changes are swapped. It's a high-impact error that's easy to trust, and it must be fixed regardless of the skill decision.
- **G-008** — Building a settings object directly in code skips all value conversion and checking. That's a silent wrong-result trap: the AI skill flags it, and the human docs never mention it. It is also the clearest example of a *kind* of content (a "common mistake" warning) that the reference format has no slot for today.
- **G-021** — Two unrelated features share a name. A reader on one reference page has no way to know the other exists. This "you'll confuse these two" knowledge spans topics, so it cannot live on either single page. It is exactly what a conventional reference cannot hold.
- **G-025** — A completion helper lives in a place a reader would never look for it, with no cross-reference. Like G-021, it needs a cross-topic "where things really live" index that the per-topic reference has no home for.

**The shape of the gap (five themes):**

- **The human docs are broadly complete on facts.** Most of what the AI skill teaches is already stated somewhere in the human docs. Usually it sits inside the reference text the documentation generates from the source code. Roughly nineteen of the gaps are facts that exist but sit buried: in a code body, a comment, or scattered across many pages. Small edits could surface them, and those same edits would help human readers too.
- **Ten places actively mislead, and they are the real blocker.** These are not omissions. The docs say one thing and the software does another (a promised fallback that never happens, swapped labels, a broken example, a feature that quietly does nothing). A human reading the reference is misled as hard as an AI. The AI skill is currently the *only* correct source for these, so the docs cannot substitute for it until they are fixed.
- **"Watch out for this" is a content type the reference format cannot hold.** The AI skill's most valuable material is the wrong-guess-plus-correction warning. A generated API reference documents what each thing *is*, not what a reader would wrongly *assume*. There is no place in it for "these two same-named things are unrelated" or "the setting you'd reach for does not exist here."
- **A few gaps only bite an AI, by design.** A human reading one reference page never confuses two same-named features, but an AI recalling both from memory does. These "cross-topic confusion" gaps have no natural home in a per-topic reference and are the strongest argument for keeping some form of guide.
- **The tutorials sometimes teach the wrong mental model.** In a few places, the friendly framing (calling the settings system "like a dataclass," or calling a reuse call "the original function") primes a reader toward code the software handles differently. Fixing these means correcting the framing, not only adding a footnote.

**What this means for the work ahead:** You can get most of the way to "the docs serve an AI" with a batch of small, low-risk edits that also improve the docs for people. But two things stand between you and dropping the skill outright.

First, ten contradictions have to be fixed at the source. That is a prerequisite, not a nice-to-have, because shipping them to an AI means shipping known bugs.

Second, a thin slice of cross-topic warning-and-routing knowledge genuinely resists living in a conventional reference. If you want it available to an AI, something skill-shaped has to carry it.

So the realistic outcome is a much smaller, focused guide rather than none at all.

**Where to look next:** Section 2 lists every gap individually. Section 3 has the exact locations and edit direction. Section 4 reports how confident each finding is and the one caveat that colors the whole report.

---

## 2. Indexed Gaps

> Plain language only. Each entry stands on its own.

**Index (scan view):**

| ID     | Category   | Title (plain language)                                                        | Confidence |
|--------|------------|-------------------------------------------------------------------------------|------------|
| G-001  | Missing    | No warning that settings fields cannot use a "default factory"                | High       |
| G-002  | Withdrawn  | *(Auto-hidden negation flag — withdrawn on review; already documented)*       | —          |
| G-003  | Partial    | Some app settings run fine but fail a strict type check                       | High       |
| G-004  | Partial    | Reusing one command's logic from another always reports "no result"           | High       |
| G-005  | Missing    | No reference for which exit code each failure produces                         | High       |
| G-006  | Missing    | A deprecated old name for a constant is undocumented                           | High       |
| G-007  | Missing    | The single-file script distribution pattern is entirely absent                | High       |
| G-008  | Missing    | Building a settings object in code skips all value conversion and checking     | High       |
| G-009  | Partial    | Setting one environment variable for a subprocess silently wipes the rest      | High       |
| G-010  | Divergent  | Docs promise progress-log lines survive automated runs; they are dropped       | High       |
| G-011  | Divergent  | Docs give two different default values for the same setting                    | High       |
| G-012  | Divergent  | The git "staged vs unstaged changes" descriptions are swapped                  | High       |
| G-013  | Partial    | The default set of git references offered for completion is unstated           | High       |
| G-014  | Missing    | No single place explains which input prompt appears for which data type        | High       |
| G-015  | Divergent  | Docs claim a formatting feature works that silently does nothing               | High       |
| G-016  | Missing    | A beta environment variable for custom themes is undocumented                  | High       |
| G-017  | Divergent  | A documented code example calls a method that does not exist                   | High       |
| G-018  | Missing    | One reserved keyboard shortcut is undocumented                                 | Medium     |
| G-019  | Divergent  | Docs state the wrong cross-reference lookup order for the docs tool            | High       |
| G-020  | Divergent  | Docs advertise passing a custom highlighter that errors               | High       |
| G-021  | Partial    | Two unrelated features share a name, with no warning either exists             | High       |
| G-022  | Partial    | A naming rule for app-function parameters is undocumented                      | High       |
| G-023  | Partial    | Two versions of the same print primitive behave differently, unexplained       | High       |
| G-024  | Partial    | Reusing a prebuilt sub-app silently ignores some of its settings               | High       |
| G-025  | Partial    | A completion helper lives in an unexpected place, uncross-referenced            | High       |
| G-026  | Implicit   | A plausibly-guessed type name does not exist (fails loudly)                    | Medium     |
| G-027  | Partial    | The secret wrapper's error-hiding behavior is undocumented on the secret feature| High      |
| G-028  | Divergent  | Docs call settings "like dataclasses," priming a wrong assumption              | Medium     |
| G-029  | Divergent  | Tutorial frames a reuse call as "the original function," priming wrong use      | Medium     |
| G-030  | Divergent  | Theme tutorial uses a beta-only environment variable with no warning           | Medium     |

> IDs are stable for the life of this report. Cite them as `G-NNN`.

---

### G-001 — No warning that settings fields cannot use a "default factory"

- **Category:** Missing
- **Expected (AI skill):** Warns that a settings field has no "default factory" option, unlike the popular data-class library developers are used to. A fresh mutable default, such as an empty list, must be supplied a specific way instead.
- **Current (human docs):** The reference lists every real option for a field but never says the "default factory" option is absent. A reader has to notice it is missing rather than be steered away from it.
- **Why it matters:** A developer or AI carrying habits from other libraries will reach for the familiar option and hit an error or a silently wrong default.
- **Additional context (swarm):** This gap and its amplifier G-028 travel together: the docs also call the settings system "like a dataclass," which makes the wrong habit more likely.
- **Confidence:** High — two independent checks confirmed the option is absent from the docs and the source.

### G-002 — *(Withdrawn)* Auto-hidden negation flag was said to be undocumented

- **Category:** Withdrawn on review.
- **What happened:** The primary pass reported that the docs never explain why one of an on/off flag pair is hidden from the help listing. A second check found this is already documented: it appears in a worked example whose comments render into the reference. The finding was withdrawn and is retained here only for traceability.
- **Confidence:** Low (contradicted, then withdrawn).

### G-003 — Some app settings run fine but fail a strict type check

- **Category:** Partial
- **Expected (AI skill):** Explains that a handful of app settings are accepted at runtime but are not part of the typed interface. Setting them through the decorator passes at runtime yet fails a strict type checker. The docs should show the type-clean way to set them.
- **Current (human docs):** The reduced set of typed options is visible in the generated signatures, but no prose explains the asymmetry or the type-clean alternative.
- **Why it matters:** Code that looks correct and runs correctly can still fail a strict type-checking step, with no documented explanation.
- **Confidence:** High — confirmed against the typed and untyped signatures; one sub-detail was tightened (see Section 4).

### G-004 — Reusing one command's logic from another always reports "no result"

- **Category:** Partial
- **Expected (AI skill):** Warns that calling one already-built command's entry point from another runs the full command machinery. It always returns a "nothing to report" result, never the inner function's own return value.
- **Current (human docs):** The tutorial shows this reuse call with no caveat, and the reference describes it only as "the original callable," implying it returns what the original returns.
- **Why it matters:** A developer who calls the reused command expecting the inner function's own return value gets the same empty result every time.
- **Additional context (swarm):** Amplified by G-029: the tutorial's "invoke the original function" framing actively teaches the wrong expectation.
- **Confidence:** High — confirmed against the reuse path and the tutorial.

### G-005 — No reference for which exit code each failure produces

- **Category:** Missing
- **Expected (AI skill):** Gives the full exit-code table: which failure produces which exit status, and whether a traceback prints.
- **Current (human docs):** The reference says only that the program exits rather than returns; the actual codes appear only inside the source and never reach the rendered docs.
- **Why it matters:** Anyone scripting or CI-testing a yuio program's exit status has no documented reference for what to expect on each failure.
- **Confidence:** High — confirmed the codes exist only in the source body.

### G-006 — A deprecated old name for a constant is undocumented

- **Category:** Missing
- **Expected (AI skill):** Notes that an older name for one grouping constant is deprecated, points to the current name, and warns the old name is intentionally hidden from the reference.
- **Current (human docs):** The current constant is documented; the deprecated alias appears nowhere, so a reader who meets it in older code has no migration signal.
- **Why it matters:** Encountering the old name in existing code leaves a reader with no documented path to the replacement.
- **Confidence:** High — confirmed the alias is excluded from the reference.

### G-007 — The single-file script distribution pattern is entirely absent

- **Category:** Missing
- **Expected (AI skill):** Shows how to ship a yuio command as one self-contained script with inline dependency metadata, run without a separate install step.
- **Current (human docs):** No mention anywhere; the install page covers only the standard install and prebuilt-file routes.
- **Why it matters:** This is a complete, self-contained usage pattern that a reader cannot discover from the docs at all. It fits well with yuio's "works in un-configured environments" pitch.
- **Confidence:** High — a full-text search of the docs and source returned nothing.

### G-008 — Building a settings object in code skips all value conversion and checking

- **Category:** Missing
- **Expected (AI skill):** Flags a top-level trap: creating or merging a settings object in code stores the values exactly as given, running no conversion or validation. A text value stays text even when the field is typed as a number. Conversion happens only when values arrive from a file, the command line, or the environment.
- **Current (human docs):** The docs describe what merging does but never state that construction skips conversion, and every worked example passes already-correct types, so the trap never surfaces.
- **Why it matters:** Copying command-line-style text values straight into a settings constructor yields silently wrong values with no error. That's the exact "compiles and runs but is wrong" failure the AI skill exists to prevent.
- **Additional context (swarm):** The reviewers rated this the single strongest case for an AI-specific guide, and G-028 shows the docs make it worse by calling the settings system "like a dataclass."
- **Confidence:** High — confirmed the behavior and the silence in the docs.

### G-009 — Setting one environment variable for a subprocess silently wipes the rest

- **Category:** Partial
- **Expected (AI skill):** Warns that the environment option for running a subprocess *replaces* the whole environment rather than adding to it. Passing a single variable drops the search path and everything else. It shows the merge-in idiom instead.
- **Current (human docs):** The option is described as "the environment variables for the command," with no hint that a value replaces rather than extends the environment.
- **Why it matters:** The natural attempt to add one variable silently breaks the subprocess, with no warning in the docs.
- **Confidence:** High — confirmed; one wording detail was tightened (see Section 4).

### G-010 — Docs promise progress-log lines survive automated runs; they are dropped

- **Category:** Divergent
- **Expected (AI skill):** States plainly that log lines written through a progress task's own channel are silently discarded outside an interactive terminal, and that guaranteed CI-visible logging must use the general logging functions instead.
- **Current (human docs):** Both the reference and a recipe explicitly promise the opposite: these lines fall back to the normal output, so "nothing is silently dropped." The software does drop them.
- **Why it matters:** A reader following this guidance concludes their automated-run logs are safe, when in fact they are being lost. This is an active bug in the published docs with real production impact.
- **Additional context (swarm):** Flagged for an operability follow-up, since silently losing CI log lines is a monitoring concern, not only a documentation one.
- **Confidence:** High — triple-confirmed against the source; the docs' promise contradicts the code.

### G-011 — Docs give two different default values for the same setting

- **Category:** Divergent
- **Expected (AI skill):** Advises passing the "maximum lines" value explicitly because its default is inconsistent across layers.
- **Current (human docs):** The same reference page states the default is one value in prose and a different value in the signature. That's a self-contradiction on a single page. The underlying widget uses a third figure entirely.
- **Why it matters:** A reader trusting the prose expects a smaller rolling log pane than they get.
- **Confidence:** High — triple-confirmed; the two figures sit on the same rendered page.

### G-012 — The git "staged vs unstaged changes" descriptions are swapped

- **Category:** Divergent
- **Expected (AI skill):** Warns that the descriptions for the staged- and unstaged-change helpers are swapped in the reference, and to trust the method names, not the descriptions.
- **Current (human docs):** Three of the four related descriptions name the wrong category: staged where it means unstaged, and vice versa. The code is correct; only the prose is inverted.
- **Why it matters:** A reader trusting the description picks the wrong helper and acts on the opposite set of changes. For example, a "you have staged changes to commit" check fires on unstaged ones instead.
- **Additional context (swarm):** Flagged for a security-adjacent follow-up, since acting on the wrong change set can leak or commit unintended content.
- **Confidence:** High — triple-confirmed; three of four descriptions are inverted (the fourth is correct).

### G-013 — The default set of git references offered for completion is unstated

- **Category:** Partial
- **Expected (AI skill):** States that reference completion defaults to branches, tags, and the current head. Remote references are not included unless asked for.
- **Current (human docs):** The option is described only as "which objects to complete"; the actual default set is visible only by reading the source.
- **Why it matters:** A developer wiring up completion may assume remote references complete by default and be surprised when they silently do not.
- **Confidence:** High — confirmed the default set lives only in the source body.

### G-014 — No single place explains which input prompt appears for which data type

- **Category:** Missing
- **Expected (AI skill):** Provides a table mapping each data type to the interactive prompt it produces: a single-choice list for a fixed set, a yes/no for a boolean, masked entry for secrets, a multi-select for small collections, and plain text otherwise. It also gives the fallback rules.
- **Current (human docs):** The reference gives one example (a fixed-set choice) and no table; the full rule set is spread across many separate handlers with no summary.
- **Why it matters:** Anyone trying to predict or control which prompt appears for a given type has to reverse-engineer it from many scattered pieces.
- **Confidence:** High — confirmed the logic is spread across many handlers with no single summary.

### G-015 — Docs claim a formatting feature works that silently does nothing

- **Category:** Divergent
- **Expected (AI skill):** Warns that one parser type ignores the "dash-case the names" marker. The check is written so it can never fire, so it should not be relied on for that behavior. A different parser type honors the marker correctly.
- **Current (human docs):** The reference states this parser type respects the marker. It does not; the marker check is a no-op there.
- **Why it matters:** A developer who sets the marker expecting dash-cased output ships a parser that silently accepts only the original, non-dash-cased names.
- **Confidence:** High — triple-confirmed; the check runs after the value has already been converted, so it never applies.

### G-016 — A beta environment variable for custom themes is undocumented

- **Category:** Missing
- **Expected (AI skill):** Notes that theme loading also overlays a theme from a file named by an environment variable, and that this file-based path is marked beta and not ready to build on.
- **Current (human docs):** The rendered docs never mention the variable. Its name and beta status live only in a source comment that does not render, and the environment-variable list omits it.
- **Why it matters:** A reader has no documented way to discover the variable exists, let alone that it is beta and should not anchor a theming workflow.
- **Additional context (swarm):** G-030 is the mirror image: the raw tutorial *does* use this variable, with no beta warning, so an AI reading the repository over-trusts it.
- **Confidence:** High — confirmed the only mention is a non-rendering comment.

### G-017 — A documented code example calls a method that does not exist

- **Category:** Divergent
- **Expected (AI skill):** States that the convenience constructor shown for stacking widgets does not exist, and gives the real way to build the stack.
- **Current (human docs):** The reference's own example calls that non-existent constructor. Copy-pasting it raises an error.
- **Why it matters:** A reader following the documented idiom verbatim gets a runtime failure.
- **Confidence:** High — triple-confirmed; the method appears nowhere in the source.

### G-018 — One reserved keyboard shortcut is undocumented

- **Category:** Missing *(narrowed on review)*
- **Expected (AI skill):** Lists three keyboard shortcuts the widget runner intercepts before a widget's own bindings, so a custom widget cannot rebind them.
- **Current (human docs):** Two of the three are already documented as reserved. Only the interrupt shortcut is undocumented anywhere.
- **Why it matters:** A widget author who tries to bind the interrupt shortcut for their own use finds it silently never fires, with no documented reason.
- **Additional context (swarm):** The primary pass listed all three as undocumented; a reviewer found two already covered, so this narrowed to the one remaining shortcut.
- **Confidence:** Medium — partially contradicted, then narrowed; the surviving claim holds.

### G-019 — Docs state the wrong cross-reference lookup order for the docs tool

- **Category:** Divergent
- **Expected (AI skill):** Gives the real lookup order an ambiguous cross-reference uses across the tool's namespaces, and notes the tool's own description is stale.
- **Current (human docs):** The bundled documentation tool's own description states one order; the code uses a different order.
- **Why it matters:** Someone authoring docs who relies on the stated order to predict which target an ambiguous reference resolves to draws the wrong conclusion when names collide.
- **Confidence:** High — triple-confirmed; the stated order is inverted relative to the code.

### G-020 — Docs advertise passing a custom highlighter that errors

- **Category:** Divergent
- **Expected (AI skill):** States that the syntax option takes only a registered syntax name, not a highlighter object, and gives the register-first-then-name path for a custom highlighter.
- **Current (human docs):** The reference advertises accepting a highlighter object directly. Passing one does not raise cleanly. Instead, it bakes an error message into the printed output.
- **Why it matters:** A reader following the "object accepted" claim gets confusing error text embedded in their output rather than a clear failure.
- **Confidence:** High — triple-confirmed against the call path.

### G-021 — Two unrelated features share a name, with no warning either exists

- **Category:** Partial
- **Expected (AI skill):** Keeps a dedicated warning that several names each refer to two unrelated things in different parts of the library, with different fields and meanings.
- **Current (human docs):** Each is documented correctly on its own page, but neither page cross-references its same-named counterpart, so a reader who has seen only one has no signal the other exists.
- **Why it matters:** A developer or AI recalling one same-named feature can apply its field order or meaning to the unrelated one, producing an error or a silently swapped-argument bug.
- **Additional context (swarm):** This is one of the "cross-topic confusion" gaps that has no home in a per-topic reference. It is a strong reason to keep some form of guide.
- **Confidence:** High — confirmed the same-named pairs are real and uncross-referenced.

### G-022 — A naming rule for app-function parameters is undocumented

- **Category:** Partial
- **Expected (AI skill):** States that one specific underscore-prefixed parameter name opts into dispatch control, and any *other* underscore-prefixed parameter name is rejected with an error.
- **Current (human docs):** The special parameter is documented thoroughly, but the rule that other underscore-prefixed names are rejected exists only in code.
- **Why it matters:** A developer adding a private-looking helper parameter hits an undocumented error with no cross-reference to why.
- **Confidence:** High — confirmed the rejection rule is undocumented.

### G-023 — Two versions of the same print primitive behave differently, unexplained

- **Category:** Partial
- **Expected (AI skill):** Explains that the raw-print primitive exists in two forms whose default-resolution differs, and when the distinction matters (only when subclassing the message channel or reading source).
- **Current (human docs):** Each form is documented on its own, but neither notes the other exists or that their defaults resolve differently.
- **Why it matters:** A developer building a custom message channel and inspecting one form's defaults can be misled about which they are looking at.
- **Confidence:** High — confirmed; note this is a low-impact edge the AI skill itself flags as narrow.

### G-024 — Reusing a prebuilt sub-app silently ignores some of its settings

- **Category:** Partial
- **Expected (AI skill):** Notes that passing an already-built sub-app for reuse keeps that sub-app's own settings, so description- and usage-style settings passed alongside it are ignored.
- **Current (human docs):** The basic reuse pattern is covered, but this "your extra settings are silently dropped" nuance and the underlying typed contract are visible only in the signatures.
- **Why it matters:** A developer trying to override a reused sub-app's description or usage has those settings silently do nothing.
- **Confidence:** High — confirmed against the reuse path.

### G-025 — A completion helper lives in an unexpected place, uncross-referenced

- **Category:** Partial
- **Expected (AI skill):** Warns that the helper used to attach a completer lives in the parsing area, not the completion area where a reader would look for it.
- **Current (human docs):** The helper is documented correctly where it lives, but nothing in the completion docs points a reader there, so the most natural search fails.
- **Why it matters:** A developer searching the completion area for how to attach a completer never finds the helper and may miss the feature entirely.
- **Additional context (swarm):** Another "where things really live" gap that needs a cross-topic index the per-topic reference lacks.
- **Confidence:** High — confirmed the helper is absent from the completion area.

### G-026 — A plausibly-guessed type name does not exist

- **Category:** Implicit
- **Expected (AI skill):** Notes that a status type is reached through the widget area only, and there is no separately-named status type in the output area a reader might guess.
- **Current (human docs):** The type is used correctly throughout, but the docs never state the guessable name does not exist. There is no natural place to state an absence.
- **Why it matters:** An AI guessing the unqualified name gets an immediate, unambiguous import error. This is the lowest-stakes finding in this report, because it fails loudly and self-corrects.
- **Confidence:** Medium — confirmed real, but down-rated as an absence-claim that fails loudly (see Section 4).

### G-027 — The secret wrapper's error-hiding behavior is undocumented on the secret feature

- **Category:** Partial
- **Expected (AI skill):** States that wrapping a parser as secret also rewrites any parsing error to hide the raw value, so a custom wrapped parser must supply a safe fallback message that never embeds the value.
- **Current (human docs):** The secret wrapper's own description covers masking but not the error-rewriting. The general "no raw value in the error" contract is documented elsewhere, but nothing connects it to the secret wrapper.
- **Why it matters:** A developer writing a custom parser for use inside the secret wrapper needs to know the wrapper enforces the no-leak contract. Without that link, the general advice is easy to miss here.
- **Additional context (swarm):** Flagged for a security-adjacent follow-up, since the missing link concerns value leakage.
- **Confidence:** High — confirmed the connection is absent from the secret feature's own docs.

### G-028 — Docs call settings "like dataclasses," priming a wrong assumption

- **Category:** Divergent
- **Expected (AI skill):** Teaches that constructing a settings object stores values as-is with no conversion (the same fact as G-008).
- **Current (human docs):** The docs call the settings system "similar to dataclasses" in several places. Where they do contrast the two, they pick the wrong difference. That leaves a reader primed to expect automatic value conversion, the kind a popular validation library performs and this one does not.
- **Why it matters:** The friendly analogy actively reinforces the wrong mental model behind G-008. Fixing it means adding a concrete counter-example, not only a note.
- **Confidence:** Medium — surfaced by one reviewer with evidence, building on the high-confidence G-008.

### G-029 — Tutorial frames a reuse call as "the original function," priming wrong use

- **Category:** Divergent
- **Expected (AI skill):** Teaches that the reuse call always reports an empty result (the same fact as G-004).
- **Current (human docs):** The tutorial and reference present the reuse call as being the original function, priming a reader to depend on its return value.
- **Why it matters:** The framing does not merely omit the caveat behind G-004. It teaches a model that contradicts it, so a fix must correct the framing.
- **Confidence:** Medium — surfaced by one reviewer with evidence, building on the high-confidence G-004.

### G-030 — Theme tutorial uses a beta-only environment variable with no warning

- **Category:** Divergent
- **Expected (AI skill):** States that the file-based theme path driven by an environment variable is beta and should not anchor a workflow (the mirror of G-016).
- **Current (human docs):** The theme tutorial's recording scripts use that variable matter-of-factly with no beta qualifier, so an AI reading the raw repository treats it as a stable, supported feature.
- **Why it matters:** This is the same variable as G-016, but the failure runs the other way, for a different reader. Here the variable is visibly present and presented as normal, so an AI recommends building on exactly what the source says not to.
- **Confidence:** Medium — surfaced by one reviewer with evidence, mirroring the high-confidence G-016.

---

## 3. Technical Details

> Engineering-grade fidelity, keyed to the Section 2 IDs. Locations use `path:line`. Effort signals assume the edit is a docstring or prose change unless noted. The withdrawn G-002 has no entry.

### How this section relates to Section 2

Each entry names where the gap lives, what specifically diverges, and the concrete edit direction. Most closures are small docstring or prose additions; the two structural residues (a canonical-location index; a cross-cutting-traps page) are the larger items.

---

#### G-001 — No warning that settings fields cannot use a "default factory"
- **Locations:** `yuio/config.py:822-970` (`field()` docstring/signature).
- **Relevant identifiers:** `field()`, `default`, `default_factory` (absent), `dataclasses.field`.
- **Specifics:** `field()` has no `default_factory`; the docstring documents every real parameter but never states the absence. Rendered from the autodoc stub `docs/source/main_api/config.rst`.
- **Remediation:** Add one sentence to `field()`'s docstring: no `default_factory`; pass the literal (`default=[]`) for a mutable default.
- **Effort signal:** Trivial — one docstring line.
- **Risks / dependencies:** None. Pairs with G-028.

#### G-003 — Some app settings run fine but fail a strict type check
- **Locations:** `yuio/app.py:512-537` (`app()` overloads), `yuio/app.py:770-789` (`App.__init__`), `yuio/app.py:1072-1105` (`subcommand()` overloads), module docstring "App settings" (~`yuio/app.py:140-162`).
- **Relevant identifiers:** `prog/usage/description/epilog/version/bug_report/is_dev_mode/doc_format` (typed on `app()`); `subcommand_required/allow_abbrev/setup_logging/theme` (untyped-only on `app()`); `help`.
- **Specifics:** Four settings are accepted by the untyped `app()` implementation but absent from its typed overloads; `App()` types all of them. Precision (Section 4): `help` is not accepted by `app()` at all, so it is not part of this asymmetry.
- **Remediation:** Add a prose note listing which settings are typed where, and the type-clean path (`App(...)` construction or attribute assignment). Correct the `help` sub-claim before use.
- **Effort signal:** Small — one prose paragraph.
- **Risks / dependencies:** None.

#### G-004 — Reusing one command's logic from another always reports "no result"
- **Locations:** `yuio/app.py:1063-1069` (`App.wrapped`), `yuio/app.py:661-666` (`CommandInfo.__call__`, `-> Literal[False]`), `docs/source/by_example/cli.rst:42-46`.
- **Relevant identifiers:** `App.wrapped`, `CommandInfo.__call__`.
- **Specifics:** `wrapped(...)` runs full dispatch via `CommandInfo.__call__`, which always returns `False`; neither docstring connects this to the reuse idiom, and the tutorial shows the call with no caveat.
- **Remediation:** Add a caveat to `App.wrapped` and the tutorial: the call returns `False`, never the inner function's value. Coordinate with G-029's framing fix.
- **Effort signal:** Small.
- **Risks / dependencies:** None.

#### G-005 — No reference for which exit code each failure produces
- **Locations:** `yuio/app.py:1231-1242` (`App.run` docstring), `yuio/app.py:1290-1302` (exit-code body).
- **Relevant identifiers:** `App.run`, `sys.exit(0/1/130/3)`.
- **Specifics:** Codes are `0` normal, `1` app/parsing/argument errors, `130` interrupt, `3` any other exception (with traceback). Present only in the body, not the docstring.
- **Remediation:** Add the exit-code table to `App.run`'s docstring.
- **Effort signal:** Small.
- **Risks / dependencies:** None.

#### G-006 — A deprecated old name for a constant is undocumented
- **Locations:** `yuio/__init__.py:124` (`GROUP = COLLAPSE  # Deprecated.`), `docs/source/main_api/util.rst`.
- **Relevant identifiers:** `GROUP`, `COLLAPSE`, `__all__`.
- **Specifics:** `GROUP` is a deprecated alias excluded from `__all__`, so autodoc never surfaces it.
- **Remediation:** Add a one-line deprecation note pointing to `COLLAPSE`. Also a candidate row for a canonical-location page (see G-021/G-025).
- **Effort signal:** Trivial.
- **Risks / dependencies:** None.

#### G-007 — The single-file script distribution pattern is entirely absent
- **Locations:** `docs/source/installation.rst` (no match); repo-wide search for "PEP 723" / "uv run --script" returns zero hits.
- **Relevant identifiers:** inline `# /// script` metadata, `uv run --script`.
- **Specifics:** The single-file adopter pattern is entirely absent from docs and docstrings.
- **Remediation:** Add a worked single-file example (shebang, inline metadata, run command) to the install or a cookbook page.
- **Effort signal:** Medium — new example content, not only a line.
- **Risks / dependencies:** None.

#### G-008 — Building a settings object in code skips all value conversion and checking
- **Locations:** `yuio/config.py:1092-1108` (`Config` docstring), module "Merging configs" (~`yuio/config.py:182-232`), `docs/source/by_example/configs.rst`.
- **Relevant identifiers:** `Config(...)`, `update()`, `|`, `|=`; contrast with `load_from_*` / `ask` / CLI / env.
- **Specifics:** Construction and merge assign verbatim; no parser runs. No counter-example anywhere; every doc example passes correct types.
- **Remediation:** Add a counter-example (`MyConfig(n="5").n == "5"`) to the `Config` docstring and the configs tutorial; state that conversion happens only on the load paths. This is also cross-cutting-trap #1: see G-021/G-025 on where the synthesis lives.
- **Effort signal:** Small.
- **Risks / dependencies:** Coordinate with G-028.

#### G-009 — Setting one environment variable for a subprocess silently wipes the rest
- **Locations:** `yuio/exec.py:342-343` (`:param env:`), `yuio/exec.py:400` (`Popen(env=...)`), `yuio/git.py:280-281` (`Repo` `:param env:`), `yuio/git.py:376`.
- **Relevant identifiers:** `exec(env=)`, `Repo(env=)`, `subprocess.Popen`.
- **Specifics:** `env=` is forwarded verbatim and *replaces* the child environment. Precision (Section 4): `Repo` does have a one-line `env=` docstring, but it too omits the replace-semantics warning.
- **Remediation:** Add the replace-not-merge warning and the `{**os.environ, ...}` idiom to both `env=` docstrings.
- **Effort signal:** Trivial.
- **Risks / dependencies:** None.

#### G-010 — Docs promise progress-log lines survive automated runs; they are dropped
- **Locations:** `yuio/io.py:3914-3937` (`LogTask` docstring, claims fallback), `yuio/io.py:3902-3905` (`_LogTaskChannel._print`, early `return`), `docs/source/cookbook/log_tasks.rst:32-40`.
- **Relevant identifiers:** `LogTask`, `LogTask.channel`, `_LogTaskChannel._print`, `_widgets_are_displayed()`.
- **Specifics:** `_print` returns early when widgets are not displayed, with no fallback. Both the docstring and the cookbook prose claim a fallback that does not exist.
- **Remediation:** Correct the docstring and the recipe: channel lines are dropped outside an interactive terminal; use module-level logging functions for guaranteed CI-visible output. **Fix at source — this is a shipped bug.**
- **Effort signal:** Small.
- **Risks / dependencies:** Operability review handoff (`devops-engineer`). Highest-priority repair.

#### G-011 — Docs give two different default values for the same setting
- **Locations:** `yuio/io.py:3915-3916` and `:param max_lines:` (~`yuio/io.py:3939-3941`) say `5`; overloads/impl `yuio/io.py:3960-3994` say `10`; `yuio/widget.py:4968` says `5`.
- **Relevant identifiers:** `LogTask.max_lines`.
- **Specifics:** Docstring default (`5`) contradicts the actual keyword default (`10`) on the same rendered page; the underlying widget uses `5`.
- **Remediation:** Reconcile to one value and correct the docstring; recommend documenting explicit-pass.
- **Effort signal:** Trivial — but decide the intended default first.
- **Risks / dependencies:** A behavior decision, not only a doc edit.

#### G-012 — The git "staged vs unstaged changes" descriptions are swapped
- **Locations:** `yuio/git.py:1197-1249` — `has_staged_changes()` (`:1199`), `get_staged_changes()` (`:1207`), `get_unstaged_changes()` (`:1233`) inverted; `has_unstaged_changes()` (`:1223-1227`) correct.
- **Relevant identifiers:** `has_staged_changes`, `get_staged_changes`, `get_unstaged_changes`, `has_unstaged_changes`; filters `change.staged`, `change.tree`/`UnmergedFileStatus`.
- **Specifics:** Three of four docstrings name the wrong category; implementations are correct. Precision (Section 4): 3-of-4, not 4-of-4.
- **Remediation:** Fix the three inverted docstrings. **Fix at source — shipped bug.**
- **Effort signal:** Trivial.
- **Risks / dependencies:** Security-adjacent handoff (`adversarial-security-analyst`).

#### G-013 — The default set of git references offered for completion is unstated
- **Locations:** `yuio/git.py:1319-1320` (`:param modes:`), `yuio/git.py:1327-1331` (default set in body).
- **Relevant identifiers:** `RefCompleter(modes=None)`, `RefCompleterMode.BRANCH/TAG/HEAD/REMOTE`.
- **Specifics:** Default resolves to `{BRANCH, TAG, HEAD}`; `REMOTE` excluded. Only the `None` signature renders, which hides the resolved set.
- **Remediation:** State the default set and the `REMOTE` exclusion in the docstring.
- **Effort signal:** Trivial.
- **Risks / dependencies:** None.

#### G-014 — No single place explains which input prompt appears for which data type
- **Locations:** `yuio/io.py:1409-1479` (`ask` docstring, one example), `yuio/parse.py:1251-1273` (`Parser.widget()` abstract), 14 `.widget()` implementations across `yuio/parse.py`.
- **Relevant identifiers:** `ask[T]`, `Parser.widget()`, `Enum`/`Bool`/`Secret`/`Set`/`Union` dispatch, `ctx.term.can_run_widgets`.
- **Specifics:** The parser→widget dispatch rules exist only across 14 scattered implementations, with no assembled summary.
- **Remediation:** Add a dispatch table (type → widget) plus the gating condition and raw-input fallback, likely on the `ask` docs.
- **Effort signal:** Medium — assembling and verifying the table.
- **Risks / dependencies:** None.

#### G-015 — Docs claim a formatting feature works that silently does nothing
- **Locations:** `yuio/parse.py:2707-2709` (`Literal` docstring), `yuio/parse.py:2717-2734` (`__init__`, check after reassignment).
- **Relevant identifiers:** `Literal`, `__yuio_by_name__`, `__yuio_to_dash_case__`, `_to_dash_case`.
- **Specifics:** `value` is reassigned to `value.name`/`value.value` before the `__yuio_to_dash_case__` check, so `type(value)` is `str`/`int` and the check never fires. The docstring claims support.
- **Remediation:** Either fix the check order in code, or correct the docstring to say `Literal` does not dash-case and steer to the `Enum` parser. **Divergence is a real bug — decide fix-vs-document.**
- **Effort signal:** Small (doc) or Small (code reorder) — a maintainer choice.
- **Risks / dependencies:** If fixed in code, verify serialization round-trip.

#### G-016 — A beta environment variable for custom themes is undocumented
- **Locations:** `yuio/theme.py:1767-1770` (`load()` docstring), `yuio/theme.py:1772` (non-rendering `# NOTE` comment), `yuio/theme.py:1777` (env var use), `docs/source/main_api/util.rst` env-var list.
- **Relevant identifiers:** `load()`, `YUIO_THEME_PATH`, `ThemeData`.
- **Specifics:** The variable and its beta status live only in a code comment; the rendered env-var list omits it.
- **Remediation:** Document the variable and its beta status in `load()`'s docstring and the env-var list. Coordinate with G-030.
- **Effort signal:** Trivial.
- **Risks / dependencies:** None.

#### G-017 — A documented code example calls a method that does not exist
- **Locations:** `yuio/widget.py:2324-2340` (`VerticalLayoutBuilder` docstring example), grep for `def builder` → none.
- **Relevant identifiers:** `VerticalLayout.builder()` (nonexistent), `VerticalLayoutBuilder()`.
- **Specifics:** The documented example calls a method that does not exist; the real path is direct construction.
- **Remediation:** Fix the example to construct `VerticalLayoutBuilder()` directly. **Fix at source — broken example.**
- **Effort signal:** Trivial.
- **Risks / dependencies:** None.

#### G-018 — One reserved keyboard shortcut is undocumented
- **Locations:** `yuio/widget.py:1490-1494` (`Widget.run()` docstring), `yuio/widget.py:1542-1553` (interception order), `yuio/widget.py:2027-2029` (`bind()` note documents Ctrl+L/F1), `yuio/widget.py:1543` (Ctrl+C raise site).
- **Relevant identifiers:** `Widget.run()`, `bind()`, `KeyboardEvent("c", ctrl=True)`.
- **Specifics:** Ctrl+L and F1 are already documented as reserved; only Ctrl+C is undocumented anywhere.
- **Remediation:** Add Ctrl+C to the reserved-keys note.
- **Effort signal:** Trivial.
- **Risks / dependencies:** None. (Narrowed from three keys to one; see Section 4.)

#### G-019 — Docs state the wrong cross-reference lookup order for the docs tool
- **Locations:** `yuio/ext/sphinx/__init__.py:311-314` (docstring states cmd→cfg→env), `yuio/ext/sphinx/domain.py:1084-1091` (`AnyXRefRole`: cfg→cmd→env, gated on `_SIG_RE`).
- **Relevant identifiers:** `cli:any`, `AnyXRefRole`, `_SIG_RE`.
- **Specifics:** The extension's own docstring states the reverse of the code's resolution order.
- **Remediation:** Correct the docstring to cfg-then-cmd-then-env (gated). **Fix at source — stale doc.**
- **Effort signal:** Trivial.
- **Risks / dependencies:** None. Niche audience (doc authors).

#### G-020 — Docs advertise passing a custom highlighter that errors
- **Locations:** `yuio/string.py:3720-3735` (`Hl` `:param syntax:`), `yuio/io.py:1199-1200` (`hl()` `:param syntax:`), `yuio/hl.py:271` (`get_highlighter`, `syntax.lower()`), `yuio/string.py:2757-2771` (`ReprContext._print` broad `except`).
- **Relevant identifiers:** `Hl`, `hl()`, `SyntaxHighlighter`, `register_highlighter`.
- **Specifics:** Docstrings advertise passing a highlighter instance; doing so throws inside `get_highlighter`, and the exception is swallowed and printed inline.
- **Remediation:** Correct the docstrings to "registered name only" and document register-then-name. **Fix at source.**
- **Effort signal:** Small.
- **Risks / dependencies:** None.

#### G-021 — Two unrelated features share a name, with no warning either exists
- **Locations:** `yuio/complete.py:842-858` (`Option(completion, comment)`) vs `yuio/widget.py:3373-3393` (`Option(value, display_text)`); `yuio/parse.py` `Map`/`Apply` vs `yuio/widget.py` `Map`/`Apply`; `yuio/io.py:3286` (`Status = yuio.widget.Task.Status`).
- **Relevant identifiers:** `Option`, `Map`, `Apply`, `Task.Status`.
- **Specifics:** Same-named, distinct types; each page is locally correct but none cross-references its counterpart.
- **Remediation:** Add cross-reference warnings on each page, and/or a consolidated canonical-location page. **This is one of the two structural residues** — the consolidated warning is a different artifact from any single docstring.
- **Effort signal:** Medium — a new cross-topic page plus per-page notes.
- **Risks / dependencies:** Overlaps G-006, G-025, G-026 as the memory-conflation cluster.

#### G-022 — A naming rule for app-function parameters is undocumented
- **Locations:** module "Controlling how sub-commands are invoked" (~`yuio/app.py:202-239`), `yuio/app.py:1437-1441` (`raise TypeError(... unknown special parameter ...)`).
- **Relevant identifiers:** `_command_info`, leading-underscore parameter rejection.
- **Specifics:** The special parameter is documented; the rule that any other underscore-prefixed name is rejected is not.
- **Remediation:** Add one sentence stating other underscore-prefixed names raise.
- **Effort signal:** Trivial.
- **Risks / dependencies:** None.

#### G-023 — Two versions of the same print primitive behave differently, unexplained
- **Locations:** `yuio/io.py:2591-2615` (`MessageChannel.raw()`), `yuio/io.py:1211-1293` (module-level `raw()`).
- **Relevant identifiers:** `MessageChannel.raw()`, `yuio.io.raw()`, `yuio.MISSING`.
- **Specifics:** Two `raw()` forms with different default-resolution; neither docstring notes the other.
- **Remediation:** Add a short cross-reference explaining the two forms and when the difference matters.
- **Effort signal:** Small. Low priority (narrow edge).
- **Risks / dependencies:** None.

#### G-024 — Reusing a prebuilt sub-app silently ignores some of its settings
- **Locations:** `yuio/app.py:1145-1154` (`registrar()` applies kwargs only when target is not already an `App`), `yuio/app.py:700-710` (`SubcommandRegistrar` Protocol).
- **Relevant identifiers:** `subcommand()`, `SubcommandRegistrar`, `usage/description/epilog/subcommand_required`.
- **Specifics:** Passing an already-built `App` reuses its settings and ignores those kwargs; not stated in prose.
- **Remediation:** Add a note to the subcommands docs.
- **Effort signal:** Small.
- **Risks / dependencies:** None.

#### G-025 — A completion helper lives in an unexpected place, uncross-referenced
- **Locations:** `yuio/parse.py:5601-5617` (`WithMeta`), absent from `yuio/complete.py`.
- **Relevant identifiers:** `WithMeta` (with `completer=`), `yuio.parse` vs `yuio.complete`.
- **Specifics:** The completer-attachment helper is canonical in the parsing module, not the completion module; no cross-reference from completion.
- **Remediation:** Add a cross-reference from the completion docs, and a canonical-location row. **Second structural residue** — pairs with G-021.
- **Effort signal:** Small (per-page note) / Medium (with the shared canonical-location page).
- **Risks / dependencies:** Same cluster as G-021.

#### G-026 — A plausibly-guessed type name does not exist
- **Locations:** `yuio/io.py:3286` (`Status = yuio.widget.Task.Status`); no standalone `Status` in `yuio/io.py`.
- **Relevant identifiers:** `Task.Status`, `yuio.io.Status` (nonexistent).
- **Specifics:** The status type is reached via the widget area only; the guessable output-area name does not exist.
- **Remediation:** A canonical-location row noting the absence. Lowest priority (fails loudly).
- **Effort signal:** Trivial.
- **Risks / dependencies:** Part of the memory-conflation cluster.

#### G-027 — The secret wrapper's error-hiding behavior is undocumented on the secret feature
- **Locations:** `yuio/parse.py:3605-3612` (`Secret` docstring), `yuio/parse.py:3646-3661` (`_replace_error`), `yuio/parse.py:584-614` (`ParsingError.fallback_msg`, well-documented with a warning).
- **Relevant identifiers:** `Secret`, `_replace_error`, `fallback_msg`, `ParsingError`.
- **Specifics:** `Secret` scrubs raw values from parsing errors; its own docstring omits this, though the general `fallback_msg` contract is documented elsewhere.
- **Remediation:** Add a sentence to `Secret`'s docstring linking to the safe-`fallback_msg` requirement.
- **Effort signal:** Trivial.
- **Risks / dependencies:** Security-adjacent handoff.

#### G-028 — Docs call settings "like dataclasses," priming a wrong assumption
- **Locations:** `docs/source/by_example/configs.rst:35`, `yuio/config.py:13`, `yuio/config.py:1105`.
- **Relevant identifiers:** "similar to dataclasses" / "just like dataclasses" / "Unlike dataclasses".
- **Specifics:** The analogy is drawn three times and contrasts on the wrong axis (instance creation), silent on the no-conversion axis that bites.
- **Remediation:** Replace or qualify the analogy; add the G-008 counter-example. Fix G-008 and G-028 together.
- **Effort signal:** Small.
- **Risks / dependencies:** Coupled to G-008.

#### G-029 — Tutorial frames a reuse call as "the original function," priming wrong use
- **Locations:** `docs/source/by_example/cli.rst:42-46`, `yuio/app.py:1063-1069`.
- **Relevant identifiers:** "invoke the original main function", `App.wrapped`.
- **Specifics:** The "this is the original function" framing primes reliance on the return value that G-004 shows is always `False`.
- **Remediation:** Reframe the tutorial and docstring; couple with G-004's caveat.
- **Effort signal:** Small.
- **Risks / dependencies:** Coupled to G-004.

#### G-030 — Theme tutorial uses a beta-only environment variable with no warning
- **Locations:** `docs/source/by_example/themes.rst:62,86,117` (`Env "YUIO_THEME_PATH" ...`), `yuio/theme.py:1772` (beta comment).
- **Relevant identifiers:** `YUIO_THEME_PATH`, `vhs` recording blocks.
- **Specifics:** The tutorial's recording scripts use the beta variable with no qualifier; a repo-reading agent over-trusts it.
- **Remediation:** Add a beta note near the tutorial usage; coordinate with G-016's rendered-docs fix.
- **Effort signal:** Trivial.
- **Risks / dependencies:** Coupled to G-016.

---

## 4. Swarm Findings

> How six secondary analyses corroborated, contradicted, or enriched the primary list. Keyed to the Section 2 IDs. This section does not introduce standalone gaps; anything worth tracking is already in Section 2.

### Swarm composition

- **Validators run:** `evidence-based-investigator` (re-verified all 27 primary gaps against source, line-level) and `adversarial-validator` (independent adversarial re-check; contradictions and provenance).
- **Augmenters run:** `content-auditor` (fact-preservation classification and portability), `junior-developer` (actor-perspective sweep; surfaced the three new gaps and the population split), `information-architect` (structural verdict on whether the docs can host the skill's content).
- **Follow-up:** a bounded round-2 analyzer pass (adjudicated the two contradictions; re-scanned for new gaps) and `project-manager` (synthesis and per-gap confidence).
- **Total runs:** 7.

### Confirmations

- **All 27 primary gaps corroborated with line-level evidence.** The investigator confirmed 27 of 27 against source, with 0 contradicted and 0 unverifiable. The content-auditor independently classified all 27 and surfaced no new gaps. The adversarial-validator confirmed 24 of 27; its two contradictions are covered below. Every gap outside those two carries at least two independent, evidence-backed confirmations.
- **The ten "Divergent" gaps are the most certain findings.** The seven original contradictions (**G-010, G-011, G-012, G-015, G-017, G-019, G-020**) were each triple-confirmed (investigator, content-auditor, and validator) with the exact divergent line pair. These are the highest-evidence findings: the reference states something the code contradicts, and three agents pointed at the same discrepancy. **G-028, G-029, G-030** extend the set as tutorial-framing divergences.
- **Precision corrections that sharpen rather than withdraw:** **G-003** (`help` is not accepted by the decorator at all: one sub-claim tightened, but the core asymmetry stands), **G-009** (the git-repo constructor does carry a one-line environment docstring, but it's still missing the replace-semantics warning), **G-012** (three of four descriptions inverted, not four).

### Contradictions

- **G-002 — WITHDRAWN.** *Disagreement:* the primary pass checked only one docstring and missed that a module-level worked example already documents the hidden-flag behavior and renders into the reference. *Adjudication:* withdrawn entirely; the fact exists elsewhere in the current state. Retained in the record, not counted active.
- **G-018 — NARROWED (Partial → Missing).** *Disagreement:* the primary pass bundled three reserved keys; two are already documented as reserved. *Adjudication:* narrowed to the one genuinely undocumented shortcut (the interrupt key), which has zero correspondence in the docs — so Missing, not Partial. A core claim survives, so it is narrowed, not withdrawn.

### Augmentations

- **The gaps split into two populations by who they hurt (actor sweep, `junior-developer`).** Population 1 (~15–19 gaps: the Missing/Partial set) is closeable by moving buried facts into the rendered reference, which helps human readers too. Population 2 (the ten Divergent gaps) is *actively wrong* documentation where a human reference reader is hurt as hard as an AI. So the skill is currently the only correct source, and these must be fixed before the docs can serve AI consumption. Applies across **G-010, G-011, G-012, G-015, G-017, G-019, G-020, G-028, G-029, G-030**.
- **A "memory-conflation" residue has no home in a per-topic reference (`junior-developer`).** **G-021, G-025, G-026,** and the negative fact in **G-001** only bite a reader who holds multiple topics in mind at once. A human reading a single page never does. Serving them from the docs means adding a cross-topic gotchas index.
- **~95% of the skill's facts port into docstrings; two structures do not (`content-auditor`).** The canonical-location warning table (over **G-006, G-021, G-025, G-026**) and the cross-cutting-trap synthesis (over **G-008** and other module-spanning facts) are agent-routing artifacts. They are not facts that slot into a single docstring.
- **Structural verdict: partial move, not a clean drop (`information-architect`).** The docs have no ownership or canonical-location index. The "watch out for this" content type is structurally foreign to a generated reference: the prose uses zero such phrasing, with only three cautionary admonitions total. The always-loaded cross-cutting-trap band, plus the skill's activation and routing contract, resist a conventional reference. Recommendation: absorb the reference-shaped content into the docs, fix the docstrings, and keep a much thinner guide for routing, cross-cutting traps, and the "use-the-source when off-map" discipline. Three open questions were raised: the delivery channel, the agent context-budget constraint, and whether the docstrings will be fixed at source.
- **Two specialist handoffs for the remediation phase (not this analysis):** a security review of **G-027** and **G-012** (secret/value-leakage adjacency), and an operability review of **G-010** (silent loss of automated-run log lines).

### Confidence summary

| Confidence | Gap IDs                                                                                                   | Interpretation                                                   |
|------------|-----------------------------------------------------------------------------------------------------------|------------------------------------------------------------------|
| High       | G-001, G-003, G-004, G-005, G-006, G-007, G-008, G-009, G-010, G-011, G-012, G-013, G-014, G-015, G-016, G-017, G-019, G-020, G-021, G-022, G-023, G-024, G-025, G-027 | Confirmed by multiple swarm agents with evidence; safe to act on.|
| Medium     | G-018, G-026, G-028, G-029, G-030                                                                         | Confirmed by some or narrowed after a contradiction; minor refinement.|
| Low        | G-002 (withdrawn)                                                                                         | Contradicted, then withdrawn; not an active gap.                 |

### The one caveat that applies to the whole report

> *These apply to the whole report, not to any single gap.* They do not affect the per-gap confidence above.

- **Both compared artifacts are provisional.** The AI skill and this gap analysis are untracked, uncommitted, produced in the same working session, single-sourced, and not yet independently reviewed by a person. Treat the whole comparison as provisional pending human review. This bears on every gap equally, so it is stated once here rather than repeated per gap, and it is deliberately kept out of the confidence scoring above.

---

*End of report. To cite a specific gap elsewhere, use its `G-NNN` ID — those IDs are stable for the life of this report.*
